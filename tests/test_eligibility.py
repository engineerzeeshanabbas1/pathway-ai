from datetime import date
import pytest
from core.models import Profile, Opportunity, Requirement, Condition
from engines.eligibility import evaluate, evaluate_all

TODAY = date(2027, 6, 1)

def profile(**kw):
    base = dict(id='p1', display_name='Test', nationality='Pakistan', country_of_residence='Pakistan', degree_level='Bachelor', field='Computer Science', semester=6, expected_graduation=date(2028, 6, 1), birth_year=2000, cgpa=3.5, cgpa_scale=4.0, skills=['Python'], certificates=['AWS Cloud'], experience_months=12, publications=1, language_scores={'IELTS': 7.0}, completed_degrees=['Bachelor'], unverified_fields=[])
    base.update(kw); return Profile(**base)

def req(field, operator, value, **kw):
    return Requirement(id='r1', opportunity_id='o1', field=field, operator=operator, value=value, description='rule', source_quote='quote', last_verified=date(2026,1,1), **kw)

def opp(r, deadline=TODAY):
    return Opportunity(id='o1', title='Test', provider='P', category='Scholarship', deadline=deadline, official_url='https://example.org', last_checked=date(2026,1,1), requirements=[r])

def status(field, op, value, p=None, unit=None):
    return evaluate(p or profile(), opp(req(field,op,value,unit=unit))).results[0].status

def test_nationality_met(): assert status('nationality','in',['Pakistan'])=='met'
def test_nationality_missing(): assert status('nationality','in',['India'])=='missing'
def test_nationality_unverified(): assert status('nationality','in',['Pakistan'],profile(unverified_fields=['nationality']))=='unverified'
def test_residence_met(): assert status('country_of_residence','in',['Pakistan'])=='met'
def test_residence_missing(): assert status('country_of_residence','in',['India'])=='missing'
def test_degree_level_met(): assert status('degree_level','in',['Bachelor'])=='met'
def test_degree_level_missing(): assert status('degree_level','in',['Master'])=='missing'
def test_completed_degree_met(): assert status('completed_degree','contains_any',['Bachelor'])=='met'
def test_completed_degree_missing(): assert status('completed_degree','contains_any',['Master'])=='missing'
def test_field_met(): assert status('field_of_study','in',['Computer Science'])=='met'
def test_field_any(): assert status('field_of_study','in',['Any'])=='met'
def test_field_missing(): assert status('field_of_study','in',['Law'])=='missing'
def test_cgpa_met(): assert status('cgpa','gte',3.0,unit='scale 4.0')=='met'
def test_cgpa_missing(): assert status('cgpa','gte',3.0,profile(cgpa=None),unit='scale 4.0')=='missing'
def test_cgpa_scale_unverified(): assert status('cgpa','gte',80,profile(cgpa_scale=100),unit='scale 4.0')=='unverified'
def test_semester_met(): assert status('semester','gte',5)=='met'
def test_semester_missing(): assert status('semester','gte',8,profile(semester=None))=='missing'
def test_semester_too_late_is_unchangeable():
    result=evaluate(profile(semester=9),opp(req('semester','lte',8))).results[0]
    assert result.status=='missing' and result.changeability=='unchangeable'
def test_graduation_window_met(): assert status('graduation_window','between',['2028-01-01','2028-12-31'])=='met'
def test_graduation_window_before_is_time():
    r=evaluate(profile(expected_graduation=date(2027,1,1)),opp(req('graduation_window','between',['2028-01-01','2028-12-31']))).results[0]
    assert r.status=='missing' and r.changeability=='time'
def test_graduation_window_passed_is_unchangeable():
    r=evaluate(profile(expected_graduation=date(2029,1,1)),opp(req('graduation_window','between',['2028-01-01','2028-12-31']))).results[0]
    assert r.status=='missing' and r.changeability=='unchangeable'
def test_age_at_deadline():
    result=evaluate(profile(birth_year=2000),opp(req('age','lte',27),date(2027,6,1)))
    assert result.results[0].status=='met' and result.as_of==date(2027,6,1)
def test_age_missing(): assert status('age','gte',18,profile(birth_year=None))=='missing'
def test_language_met(): assert status('language_test','gte',{'IELTS':6.5,'TOEFL':90})=='met'
def test_language_missing(): assert status('language_test','gte',{'TOEFL':90},profile(language_scores={}))=='missing'
def test_experience_met(): assert status('experience_months','gte',6)=='met'
def test_experience_missing(): assert status('experience_months','gte',20,profile(experience_months=0))=='missing'
def test_publications_met(): assert status('publications','gte',1)=='met'
def test_publications_missing(): assert status('publications','gte',2,profile(publications=0))=='missing'
def test_certificate_met(): assert status('certificate','contains_any',['aws'])=='met'
def test_certificate_missing(): assert status('certificate','contains_any',['Azure'])=='missing'
def test_skill_met(): assert status('skill','contains_any',['python'])=='met'
def test_skill_missing(): assert status('skill','contains_any',['Rust'])=='missing'
def test_documents_manual_unverified(): assert status('documents','manual','Two letters')=='unverified'
def test_other_manual_unverified(): assert status('other','manual','Condition')=='unverified'
def test_unverified_profile_field(): assert status('experience_months','gte',3,profile(unverified_fields=['experience_months']))=='unverified'
def test_applies_if_not_applicable():
    r=req('experience_months','gte',5,applies_if=Condition(field='nationality',operator='in',value=['India']))
    assert evaluate(profile(),opp(r)).results[0].status=='not_applicable'
def test_preferred_never_changes_verdict():
    baseline = evaluate(profile(), opp(req('nationality','in',['Pakistan'], approval_state='proposed'))).verdict
    r=req('nationality','in',['India'],classification='preferred')
    assert evaluate(profile(),opp(r)).verdict == baseline == 'needs_verification'
def test_unchangeable_missing_not_eligible(): assert evaluate(profile(),opp(req('nationality','in',['India']))).verdict=='not_eligible'
def test_addressable_missing_not_yet_eligible(): assert evaluate(profile(),opp(req('experience_months','gte',50))).verdict=='not_yet_eligible'
def test_unverified_only_needs_verification(): assert evaluate(profile(),opp(req('documents','manual','Letter'))).verdict=='needs_verification'
def test_all_met_eligible(): assert evaluate(profile(),opp(req('nationality','in',['Pakistan']))).verdict=='eligible'
def test_readiness_arithmetic():
    o=opp(req('nationality','in',['Pakistan'])); o.requirements.append(req('experience_months','gte',99))
    res=evaluate(profile(),o); assert res.readiness_pct==50 and res.mandatory_total==2

def test_unapproved_only_requirements_never_produce_false_eligibility():
    r=req('nationality','in',['India'],approval_state='proposed')
    res=evaluate(profile(),opp(r)); assert res.results==[] and res.verdict=='needs_verification'
def test_evaluate_all_maps_ids(): assert list(evaluate_all(profile(),[opp(req('nationality','in',['Pakistan']))]))==['o1']

