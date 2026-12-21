# SPDX-License-Identifier: GPL-2.0-only
import json
from cmk.agent_based.v2 import AgentSection, CheckPlugin, Service, Result, State, Metric, get_value_store


def parse_os(string_table):
    return json.loads(string_table[0][0]) if string_table else None


agent_section_veeam_native_os = AgentSection(name='veeam_native_os', parse_function=parse_os)


def service_units(section):
    return {key[8:]: row for key, row in section.get('items', {}).items()
            if key.startswith('Service ')}


def discover_os(section):
    yield Service(item='Exporter')
    hidden = set(section.get('hidden', []))
    units = service_units(section)
    if units:
        yield Service(item='Services', parameters={'discovered_units': sorted(units)})
    for item in section.get('items', {}):
        if item not in hidden and not item.startswith('Service '):
            yield Service(item=item)


def check_services(params, section):
    units = service_units(section)
    if not units:
        yield Result(state=State.UNKNOWN, summary='No service states received from Node Exporter')
        return
    allowed = {s.strip() for s in params.get('allowed_stopped', '').split(',') if s.strip()}
    expected = set(params.get('discovered_units', ())) | allowed
    issues, details = [], []
    severity = State.OK
    running = accepted = 0
    for name in sorted(expected | set(units)):
        row = units.get(name, {})
        status = row.get('state', 'missing')
        source = row.get('source', 'no sample')
        note = ''
        if status in ('running', 'active', 'up'):
            running += 1
        elif status in ('stopped', 'inactive') and name in allowed:
            accepted += 1
            note = ' (allowed)'
        else:
            issues.append(f'{name}: {status}')
            if status in ('failed', 'stopped', 'inactive', 'dead', 'down'):
                severity = State.CRIT
            elif status in ('activating', 'deactivating', 'reloading'):
                if severity == State.OK:
                    severity = State.WARN
            elif severity != State.CRIT:
                severity = State.UNKNOWN
        details.append(f'{name}: {status}{note} [{source}]')
    counts = f'{len(details)} services, {running} running, {accepted} stopped as allowed'
    if issues:
        summary = ', '.join(issues[:5])
        if len(issues) > 5:
            summary += f', +{len(issues)-5} more'
    else:
        summary = 'All services OK, ' + counts
    yield Result(state=severity, summary=summary, details='\n'.join([counts]+details))


def usage(percent, params, label, key):
    warn = params.get(key+'_warn',params.get('warn',85))
    crit = params.get(key+'_crit',params.get('crit',95))
    if warn >= crit:
        yield Result(state=State.UNKNOWN, summary='WARN must be lower than CRIT')
        return
    state = State.CRIT if percent >= crit else State.WARN if percent >= warn else State.OK
    yield Result(state=state, summary=f'{label} {percent:.1f}%')
    yield Metric('veeam_os_used_pct', percent, levels=(warn, crit), boundaries=(0, 100))


def rates(data, now):
    store = get_value_store()
    counters = {k:v for k,v in data.items() if k != 'io_now'}
    previous = store.get('sample')
    if previous and now == previous[0]:
        previous = store.get('prior')
    elif not previous or now > previous[0]:
        if previous:
            store['prior'] = previous
        store['sample'] = [now, counters]
    if not previous or now <= previous[0]:
        return {}
    if all(key.isdecimal() for key in counters) and previous[1].keys() != counters.keys():
        return {}
    elapsed = now - previous[0]
    return {k:(v-previous[1][k])/elapsed for k,v in counters.items()
            if k in previous[1] and v >= previous[1][k]}


def disk_metrics(rate, data, params):
    for direction, counter in [('read','reads'),('write','writes')]:
        ops = rate.get(counter+'_completed_total')
        if ops is None:
            continue
        yield Metric('veeam_os_'+direction+'_iops', ops)
        text = f'{direction} {ops:.2f} IOPS'
        state = State.OK
        seconds = rate.get(direction+'_time_seconds_total')
        if ops > 0 and seconds is not None:
            latency = seconds*1000/ops
            text += f', {latency:.2f} ms'
            levels = params.get('latency')
            if levels:
                warn, crit = levels['warn'], levels['crit']
                if warn >= crit:
                    yield Result(state=State.UNKNOWN, summary='Invalid latency thresholds')
                    return
                state = State.CRIT if latency >= crit else State.WARN if latency >= warn else State.OK
            yield Metric('veeam_os_'+direction+'_latency_ms', latency,
                         levels=(warn,crit) if levels else None)
        yield Result(state=state, summary=text)
    if 'io_time_seconds_total' in rate:
        busy = min(100.0,100*rate['io_time_seconds_total'])
        levels = None
        state = State.OK
        if 'busy_warn' in params or 'busy_crit' in params:
            warn, crit = params.get('busy_warn',85),params.get('busy_crit',95)
            if warn >= crit:
                yield Result(state=State.UNKNOWN, summary='Invalid busy time thresholds')
                return
            levels = (warn,crit)
            state = State.CRIT if busy >= crit else State.WARN if busy >= warn else State.OK
        yield Metric('veeam_os_busy_pct',busy,levels=levels,boundaries=(0,100))
        yield Result(state=state,summary=f'Busy {busy:.1f}%')
    if 'io_time_weighted_seconds_total' in rate:
        queue = rate['io_time_weighted_seconds_total']
        yield Metric('veeam_os_queue_depth',queue)
        yield Result(state=State.OK, summary=f'Avg queue {queue:.2f}')
    if 'io_now' in data:
        yield Metric('veeam_os_inflight',data['io_now'])


def check_os(item, params, section):
    if section.get('error'):
        yield Result(state=State.CRIT if item == 'Exporter' else State.UNKNOWN, summary=section['error'])
        return
    if item == 'Exporter':
        problems = ['Missing: '+', '.join(section['missing'])] if section['missing'] else []
        ignored = {name.strip() for name in params.get('ignored_collectors', '').split(',') if name.strip()}
        failures = set(section['failed'])
        active = sorted(failures - ignored)
        muted = sorted(failures & ignored)
        details = []
        if active:
            problems.append(f'{len(active)} failed collectors: '+', '.join(active[:3])+(' ...' if len(active)>3 else ''))
            details.append('Failed collectors: '+', '.join(active))
        summary = ', '.join(problems) or 'HTTPS /metrics OK'
        if muted:
            summary += f', ignored collectors: {len(muted)}'
            details.append('Ignored failures: '+', '.join(muted))
        if section.get('service_metrics'):
            details.append('Service metric names: '+', '.join(section['service_metrics']))
        if section.get('hidden'):
            details.append('Excluded from new discovery: '+', '.join(sorted(section['hidden'])))
        yield Result(state=State.WARN if problems else State.OK, summary=summary,
                     details='\n'.join([summary]+details))
        return
    if item == 'Services':
        yield from check_services(params, section)
        return
    data = section['items'].get(item)
    if not data:
        yield Result(state=State.UNKNOWN, summary='Missing from latest scrape')
        return
    try:
        if item.startswith('Service '):
            status = data['state']
            state = (State.OK if status in ('active','running','up') else
                     State.CRIT if status in ('failed','inactive','stopped','dead','down') else
                     State.WARN if status in ('activating','deactivating','reloading') else State.UNKNOWN)
            yield Result(state=state,summary='State: '+status,details='Source: '+data['source'])
        elif item == 'Load':
            values = [data[k] for k in ('load1','load5','load15')]
            yield Result(state=State.OK, summary='1/5/15 min: %.2f / %.2f / %.2f' % tuple(values))
            for minutes, value in zip((1,5,15), values):
                yield Metric('load%d' % minutes, value)
        elif item == 'Uptime':
            seconds = data['time_seconds'] - data['boot_time_seconds']
            yield Result(state=State.OK, summary='%dd %dh %dm' % (seconds//86400, seconds//3600%24, seconds//60%60))
            yield Metric('uptime', seconds)
        elif item in ('RAM','Swap') or item.startswith('Filesystem '):
            if item.startswith('Filesystem '):
                if data.get('device_error'):
                    yield Result(state=State.CRIT, summary='Filesystem device error')
                    return
                if data.get('readonly'):
                    yield Result(state=State.WARN, summary='Read-only')
                total, free = data['size_bytes'], data['avail_bytes']
            else:
                total, free = data['total'], data['free']
            if total == 0 and item == 'Swap':
                yield Result(state=State.OK, summary='No swap configured')
                return
            if total <= 0 or free < 0 or free > total:
                yield Result(state=State.UNKNOWN, summary='Invalid capacity')
                return
            yield from usage(100*(total-free)/total, params, 'Used incl. reserved' if item.startswith('Filesystem ') else 'Used', 'fs' if item.startswith('Filesystem ') else item.lower())
            yield Result(state=State.OK, summary='Available %.2f of %.2f GiB' % (free/2**30,total/2**30))
            yield Metric('veeam_os_available_bytes', free)
        else:
            rate = rates(data,section['timestamp'])
            if item == 'CPU':
                required = set(data)
            elif item == 'Swap IO':
                required = {'pswpin','pswpout'}
            elif item.startswith('Disk '):
                required = {'read_bytes_total','written_bytes_total'}
            else:
                required = {'receive_bytes_total','transmit_bytes_total'}
            if not required.issubset(data):
                yield Result(state=State.UNKNOWN,summary='Missing counters: '+', '.join(sorted(required-set(data))))
                return
            if not required.issubset(rate):
                yield Result(state=State.OK,summary='Waiting for second sample')
                return
            if item == 'CPU':
                busy = 100*(1-sum(rate.values())/len(rate))
                yield from usage(max(0,min(100,busy)), params, 'Utilization','cpu')
            elif item == 'Swap IO':
                for key in ('pswpin','pswpout'):
                    yield Metric('veeam_os_'+key,rate[key])
                yield Result(state=State.OK,summary='In %.2f, out %.2f pages/s' % (rate['pswpin'],rate['pswpout']))
            else:
                keys = ('read','written') if item.startswith('Disk ') else ('receive','transmit')
                for key in keys:
                    speed = rate[key+'_bytes_total']
                    yield Result(state=State.OK, summary=f'{key} {speed/2**20:.3f} MiB/s')
                    yield Metric('veeam_os_'+key+'_bytes_per_sec',speed)
                    errors = rate.get(key+'_errs_total')
                    if errors is not None:
                        yield Metric('veeam_os_'+key+'_errors_per_sec',errors)
                        if errors > 0:
                            yield Result(state=State.WARN, summary=f'{key} errors {errors:.3g}/s')
                if item.startswith('Disk '):
                    yield from disk_metrics(rate,data,params)
    except KeyError as exc:
        yield Result(state=State.UNKNOWN, summary=f'Missing metric {exc}')


check_plugin_veeam_native_os = CheckPlugin(
    name='veeam_native_os', service_name='Veeam OS %s',
    discovery_function=discover_os, check_function=check_os,
    check_default_parameters={'warn':85,'crit':95}, check_ruleset_name='veeam_native_os')
