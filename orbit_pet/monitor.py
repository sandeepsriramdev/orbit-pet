"""Read-only telemetry. No arbitrary command execution."""
from __future__ import annotations
from dataclasses import dataclass
import csv
import subprocess
import shutil
import psutil


@dataclass(frozen=True)
class GPU:
    name: str
    utilization: int
    temperature: int
    used_mib: int
    total_mib: int


@dataclass(frozen=True)
class Metrics:
    cpu: float
    ram: float
    ram_used_gib: float
    ram_total_gib: float
    gpus: tuple[GPU, ...] = ()

    def summary(self) -> str:
        lines = [f"CPU {self.cpu:.0f}%   |   RAM {self.ram_used_gib:.1f}/{self.ram_total_gib:.1f} GiB ({self.ram:.0f}%)"]
        lines += [f"{g.name}: {g.utilization}% · {g.temperature}°C · VRAM {g.used_mib/1024:.1f}/{g.total_mib/1024:.1f} GiB" for g in self.gpus]
        if not self.gpus:
            lines.append("NVIDIA GPU telemetry unavailable")
        return "\n".join(lines)


def parse_gpus(raw: str) -> tuple[GPU, ...]:
    result = []
    for row in csv.reader(raw.splitlines()):
        if len(row) != 5:
            continue
        try:
            name, util, temp, used, total = [v.strip() for v in row]
            result.append(GPU(name, int(util), int(temp), int(used), int(total)))
        except ValueError:
            continue
    return tuple(result)


def collect() -> Metrics:
    mem = psutil.virtual_memory()
    gpus = ()
    program = shutil.which("nvidia-smi")
    if program:
        try:
            proc = subprocess.run([program, "--query-gpu=name,utilization.gpu,temperature.gpu,memory.used,memory.total",
                                   "--format=csv,noheader,nounits"],
                                  capture_output=True, text=True, timeout=3, check=True)
            gpus = parse_gpus(proc.stdout)
        except (OSError, subprocess.SubprocessError):
            pass
    return Metrics(psutil.cpu_percent(interval=0.15), mem.percent,
                   (mem.total - mem.available) / 2**30, mem.total / 2**30, gpus)


class ActivityTracker:
    """Two busy samples then three idle samples. A heuristic, not a job-completion detector."""
    def __init__(self):
        self.busy = 0
        self.idle = 0
        self.armed = False

    def update(self, metrics: Metrics) -> bool:
        if not metrics.gpus:
            self.busy = self.idle = 0
            self.armed = False
            return False
        utilization = max(g.utilization for g in metrics.gpus)
        if utilization >= 65:
            self.busy += 1
            self.idle = 0
            if self.busy >= 2:
                self.armed = True
        elif utilization <= 15:
            self.busy = 0
            self.idle += 1
            if self.armed and self.idle >= 3:
                self.armed = False
                return True
        else:
            self.busy = self.idle = 0
        return False
