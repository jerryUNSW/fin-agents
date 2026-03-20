"""
Shared runtime state across all agents.
Controls whether agents are active or paused.
"""

# Global flag — when False, all agents are silenced
ACTIVE = True

def stop():
    global ACTIVE
    ACTIVE = False

def start():
    global ACTIVE
    ACTIVE = True

def is_active() -> bool:
    return ACTIVE
