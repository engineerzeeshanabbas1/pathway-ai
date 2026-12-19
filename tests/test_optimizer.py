from datetime import date
from core import config
from core.models import Profile, Opportunity, Requirement
from engines.optimizer import simulate, rank_unlocks, group_unseen
from engines.eligibility import evaluate_all

def make_profile(**kw):
    data=dict(id='p',display_name='Student',nationality='Pakistan',country_of_residence='Pakistan',degree_level='Bachelor',field='Computer Science',semester=6,birth_year=2000,cgpa=3.4,cgpa_scale=4.0,experience_months=2,publications=0,language_scores={},skills=[],certificates=[],completed_degrees=[])
    data.update(kw); return Profile(**data)
def make_opp(id='o',field='language_test',value=None,deadline=date(2027,12,1)):
    value = value if value is not None else {'IELTS':6.5}
    r=Requirement(id=id+'-r1',opportunity_id=id,field=field,operator='gte' if field in {'language_test','experience_months','cgpa'} else 'contains_any',value=value,unit='scale 4.0' if field=='cgpa' else None,classification='mandatory',description='need',source_quote='source',last_verified=date(2026,1,1))
    return Opportunity(id=id,title=id,provider='P',category='Scholarship',deadline=deadline,official_url='https://example.org',last_checked=date(2026,1,1),requirements=[r])
def test_simulate_does_not_mutate_profile():
    p=make_profile(); before=list(p.certificates); simulate(p,[make_opp('c','certificate',['AWS'])],{'certificates':['AWS']}); assert p.certificates==before

def test_rank_unlocks_language_score():
    p=make_profile(); opp=make_opp(); ranked=rank_unlocks(p,[opp]); assert ranked and ranked[0].changes['language_scores']['IELTS']==6.5 and 'o' in ranked[0].unlocks

def test_grouping_buckets():
    p=make_profile(language_scores={'IELTS':7}); opps=[make_opp('eligible'),make_opp('one'),make_opp('future','experience_months',20)]
    res=evaluate_all(p,opps); groups=group_unseen(p,opps,res)
    assert 'eligible' in groups['eligible_now'] and 'one' in groups['eligible_now'] and 'future' in groups['one_step_away']

def test_closed_opportunities_excluded(monkeypatch):
    monkeypatch.setattr(config,'today',lambda:date(2027,1,1))
    p=make_profile(language_scores={'IELTS':7}); closed=make_opp('closed',deadline=date(2026,12,31)); opened=make_opp('open',deadline=date(2027,2,1))
    groups=group_unseen(p,[closed,opened],evaluate_all(p,[closed,opened])); assert all('closed' not in v for v in groups.values())
    assert 'closed' not in rank_unlocks(p,[closed]) if rank_unlocks(p,[closed]) else True
