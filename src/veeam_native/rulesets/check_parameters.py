# SPDX-License-Identifier: GPL-2.0-only
# Copyright (c) 2026 Pawel Wladzinski
from cmk.rulesets.v1 import Title, Help
from cmk.rulesets.v1.form_specs import Dictionary, DictElement, String, Integer, BooleanChoice, DefaultValue, SingleChoice, SingleChoiceElement, validators
from cmk.rulesets.v1.rule_specs import CheckParameters, HostAndItemCondition, Topic

def form():
    return Dictionary(elements={
        'age_policy': DictElement(parameter_form=SingleChoice(
            title=Title('Last backup age monitoring'),
            prefill=DefaultValue('off'),
            elements=[
                SingleChoiceElement(name='off', title=Title('Disabled (status and result only)')),
                SingleChoiceElement(name='daily', title=Title('Daily: WARN after 30 h, CRIT after 48 h')),
                SingleChoiceElement(name='weekly', title=Title('Weekly: WARN after 8 days, CRIT after 10 days')),
                SingleChoiceElement(name='monthly', title=Title('Monthly: WARN after 35 days, CRIT after 40 days')),
                SingleChoiceElement(name='custom', title=Title('Custom thresholds (below)')),
            ],
        )),
        'age_warn_hours': DictElement(parameter_form=Integer(
            title=Title('Custom backup age WARN (hours)'),
            prefill=DefaultValue(36), custom_validate=(validators.NumberInRange(min_value=1),),
        )),
        'age_crit_hours': DictElement(parameter_form=Integer(
            title=Title('Custom backup age CRIT (hours)'),
            prefill=DefaultValue(72), custom_validate=(validators.NumberInRange(min_value=1),),
        )),
        'disabled': DictElement(parameter_form=SingleChoice(
            title=Title('State for disabled jobs'), prefill=DefaultValue('warn'),
            elements=[
                SingleChoiceElement(name='warn', title=Title('WARN')),
                SingleChoiceElement(name='crit', title=Title('CRIT')),
                SingleChoiceElement(name='ok', title=Title('OK')),
            ],
        )),
        'no_result': DictElement(parameter_form=SingleChoice(
            title=Title('State when no execution result exists'), prefill=DefaultValue('warn'),
            elements=[
                SingleChoiceElement(name='warn', title=Title('WARN')),
                SingleChoiceElement(name='unknown', title=Title('UNKNOWN')),
                SingleChoiceElement(name='ok', title=Title('OK')),
            ],
        )),
        'age_disabled': DictElement(parameter_form=BooleanChoice(
            title=Title('Apply backup age thresholds also to inactive/disabled jobs')),
        ),
    })

rule_spec_veeam_native_jobs=CheckParameters(name='veeam_native_jobs',title=Title('Veeam Job Monitoring'),topic=Topic.APPLICATIONS,parameter_form=form,condition=HostAndItemCondition(item_title=Title('Backup job or VM name')))


def repository_form():
    return Dictionary(elements={
        'free_warn_percent': DictElement(parameter_form=Integer(title=Title('Free space WARN at or below (%)'),prefill=DefaultValue(20),custom_validate=(validators.NumberInRange(min_value=0,max_value=100),))),
        'free_crit_percent': DictElement(parameter_form=Integer(title=Title('Free space CRIT at or below (%)'),prefill=DefaultValue(10),custom_validate=(validators.NumberInRange(min_value=0,max_value=100),))),
    })

rule_spec_veeam_native_repositories=CheckParameters(name='veeam_native_repositories',title=Title('Veeam Repository space thresholds'),topic=Topic.APPLICATIONS,parameter_form=repository_form,condition=HostAndItemCondition(item_title=Title('Veeam repository name')))


def os_form():
    elements = {
        key: DictElement(parameter_form=Integer(title=Title(title),prefill=DefaultValue(level),
            custom_validate=(validators.NumberInRange(min_value=0,max_value=100),)))
        for key,title,level in (('warn','WARN at usage (%)',85),('crit','CRIT at usage (%)',95))
    }
    for key, title in [('cpu','CPU'), ('ram','RAM'), ('swap','Swap'), ('fs','Filesystem'), ('busy','Disk busy time')]:
        for level, default in [('warn',85),('crit',95)]:
            elements[key+'_'+level] = DictElement(parameter_form=Integer(
                title=Title(title+' '+level.upper()+' (%)'), prefill=DefaultValue(default),
                custom_validate=(validators.NumberInRange(min_value=0,max_value=100),)))
    elements['latency'] = DictElement(parameter_form=Dictionary(title=Title('Disk mean latency thresholds'), elements={
        key: DictElement(required=True,parameter_form=Integer(title=Title(key.upper()+' (ms)'),
            prefill=DefaultValue(default),custom_validate=(validators.NumberInRange(min_value=1),)))
        for key,default in [('warn',20),('crit',50)]}))
    elements['allowed_stopped'] = DictElement(parameter_form=String(
        title=Title('Allowed stopped services'),
        help_text=Help('Exact unit names including .service, separated by commas. Running and stopped are accepted. Failed and missing states still alert. Applies to the Services item.')))
    elements['ignored_collectors'] = DictElement(parameter_form=String(
        title=Title('Ignored exporter collectors (comma-separated exact names)')))
    return Dictionary(elements=elements)


rule_spec_veeam_native_os = CheckParameters(
    name='veeam_native_os', title=Title('Veeam OS usage, services, disk latency and exporter'),
    topic=Topic.APPLICATIONS, parameter_form=os_form,
    condition=HostAndItemCondition(item_title=Title('OS item')))
