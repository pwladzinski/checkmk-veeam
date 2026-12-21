# SPDX-License-Identifier: GPL-2.0-only
"""Graphing API v1. Keep the 1.x metric names for existing history."""
from cmk.graphing.v1 import Title
from cmk.graphing.v1.graphs import Graph, MinimalRange
from cmk.graphing.v1.metrics import Color, DecimalNotation, IECNotation, Metric, Unit
from cmk.graphing.v1.perfometers import Closed, FocusRange, Open, Perfometer


def _group(name, title, symbol, lines, percent=False):
    unit = Unit(IECNotation(symbol) if symbol in ('B','B/s') else DecimalNotation(symbol))
    keys = []
    for key, label, color in lines:
        key = 'veeam_'+key
        keys.append(key)
        globals()['metric_'+key] = Metric(name=key,title=Title(label),unit=unit,color=color)
    name = 'veeam_'+name
    globals()['graph_'+name] = Graph(name=name,title=Title(title),simple_lines=keys,
                                     minimal_range=MinimalRange(0,100) if percent else None)
    if percent:
        globals()['perfometer_'+name] = Perfometer(name=name,segments=keys,
            focus_range=FocusRange(Closed(0),Closed(100)))


_group('os_usage','Utilization','%', [('os_used_pct','Used',Color.BLUE)],True)
_group('repo_usage','Repository utilization','%', [('repository_used_pct','Used',Color.BLUE)],True)
_group('disk_busy','Disk busy time','%', [('os_busy_pct','Busy',Color.GREEN)],True)
_group('free_space','Available memory or space','B',[('os_available_bytes','Available',Color.GREEN)])
_group('repo_space','Repository space','GB',[
    ('repository_free_gb','Free',Color.GREEN),('repository_capacity_gb','Capacity',Color.BLUE)])
_group('repo_free','Free repository space','%',[('repository_free_percent','Free',Color.GREEN)])
_group('disk_throughput','Disk throughput','B/s',[
    ('os_read_bytes_per_sec','Read',Color.BLUE),('os_written_bytes_per_sec','Write',Color.ORANGE)])
_group('disk_iops','Disk operations','IOPS',[
    ('os_read_iops','Reads',Color.BLUE),('os_write_iops','Writes',Color.ORANGE)])
_group('disk_latency','Mean time per completed I/O','ms',[
    ('os_read_latency_ms','Read',Color.BLUE),('os_write_latency_ms','Write',Color.ORANGE)])
_group('disk_queue','Outstanding disk requests','requests',[
    ('os_queue_depth','Interval average',Color.BLUE),('os_inflight','At sample time',Color.ORANGE)])
_group('nic','Network throughput','B/s',[
    ('os_receive_bytes_per_sec','Receive',Color.GREEN),('os_transmit_bytes_per_sec','Transmit',Color.BLUE)])
_group('errors','Interface errors','errors/s',[
    ('os_receive_errors_per_sec','Receive',Color.ORANGE),('os_transmit_errors_per_sec','Transmit',Color.RED)])
_group('paging','Swap activity','pages/s',[
    ('os_pswpin','Swap in',Color.BLUE),('os_pswpout','Swap out',Color.ORANGE)])
_group('rest_duration','REST collection time','s',[('api_duration','Elapsed',Color.BLUE)])
_group('rest_requests','REST requests','requests',[('api_requests','Requests',Color.BLUE)])
_group('jobs_total','Job inventory','jobs',[('job_count','Jobs',Color.BLUE)])

perfometer_veeam_nic = Perfometer(name='veeam_nic',focus_range=FocusRange(Closed(0),Open(1048576)),
    segments=['veeam_os_receive_bytes_per_sec','veeam_os_transmit_bytes_per_sec'])
