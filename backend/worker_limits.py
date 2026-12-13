"""Windows equivalent of the child-only POSIX CPU and memory ceilings."""

import os

_job = None


def windows_limits(seconds, mib):
    import win32api
    import win32job as jobs

    global _job
    _job = jobs.CreateJobObject(None, None)
    kind = jobs.JobObjectExtendedLimitInformation
    info = jobs.QueryInformationJobObject(_job, kind)
    basic = info["BasicLimitInformation"]
    basic["LimitFlags"] |= jobs.JOB_OBJECT_LIMIT_PROCESS_MEMORY | jobs.JOB_OBJECT_LIMIT_PROCESS_TIME
    basic["PerProcessUserTimeLimit"] = seconds * 10_000_000
    info["ProcessMemoryLimit"] = mib * 1024**2
    jobs.SetInformationJobObject(_job, kind, info)
    jobs.AssignProcessToJobObject(_job, win32api.GetCurrentProcess())


def environment():
    env = {"LC_ALL": "C"}
    if os.name == "nt":
        env["SystemRoot"] = os.environ["SystemRoot"]
    return env
