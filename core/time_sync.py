"""NTP 多源时钟偏差测量。

只读取外部时间并估算本机偏差；绝不修改系统时钟，也不作为业务单元的强制门禁。
"""
from __future__ import annotations

import socket
import statistics
import struct
import time
from typing import Any, Callable

NTP_EPOCH_DELTA = 2_208_988_800
DEFAULT_SERVERS = (
    "time.cloudflare.com",
    "time.google.com",
    "ntp.aliyun.com",
    "ntp.tencent.com",
)

def _ntp_timestamp(raw: bytes) -> float:
    seconds, fraction = struct.unpack("!II", raw)
    return seconds - NTP_EPOCH_DELTA + fraction / 2**32

def query_ntp(server: str, timeout: float = 2.0,
              socket_factory: Callable[..., Any] | None = None,
              wall_clock: Callable[[], float] = time.time) -> dict[str, float | str]:
    """查询单个 NTP 服务，返回 offset/delay（秒）；网络错误由调用方逐源隔离。"""
    factory = socket_factory or socket.socket
    packet = bytearray(48)
    packet[0] = 0x23  # LI=0, VN=4, Mode=3
    t1 = wall_clock()
    tx = t1 + NTP_EPOCH_DELTA
    sec = int(tx)
    frac = int((tx - sec) * 2**32)
    struct.pack_into("!II", packet, 40, sec, frac)
    with factory(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.settimeout(timeout)
        sock.sendto(packet, (server, 123))
        data, _ = sock.recvfrom(512)
    t4 = wall_clock()
    if len(data) < 48:
        raise ValueError("short_ntp_packet")
    mode = data[0] & 0x07
    leap = data[0] >> 6
    stratum = data[1]
    if mode not in (4, 5):
        raise ValueError("invalid_ntp_mode")
    if data[24:32] != bytes(packet[40:48]):
        raise ValueError("invalid_ntp_originate_timestamp")
    if leap == 3 or stratum == 0 or stratum > 15:
        raise ValueError("unsynchronized_ntp_server")
    t2, t3 = _ntp_timestamp(data[32:40]), _ntp_timestamp(data[40:48])
    offset = ((t2 - t1) + (t3 - t4)) / 2
    delay = (t4 - t1) - (t3 - t2)
    return {"server": server, "offset_seconds": offset, "delay_seconds": delay}

def measure_clock_offset(servers: tuple[str, ...] = DEFAULT_SERVERS,
                         timeout: float = 2.0, min_success: int = 2,
                         query: Callable[..., dict] | None = None) -> dict[str, Any]:
    """多源取样并用中位数估计偏差；单源失败不影响其他来源。"""
    sampler = query or query_ntp
    samples, failures = [], []
    for server in servers:
        try:
            samples.append(sampler(server, timeout=timeout))
        except Exception as exc:  # noqa: BLE001 — source-level failure isolation
            failures.append({"server": server, "error_type": type(exc).__name__})
    if len(samples) < min_success:
        return {"status": "insufficient_sources", "samples": samples,
                "failures": failures, "required": min_success}
    offsets = [float(x["offset_seconds"]) for x in samples]
    return {"status": "measured", "offset_seconds": statistics.median(offsets),
            "sample_count": len(samples), "samples": samples, "failures": failures,
            "note": "仅报告偏差，不自动校准或修改系统时间"}
