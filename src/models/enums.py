from enum import Enum

class ResourceType(str, Enum):
    FUNDS = "Funds"
    MEDIA = "Media"
    CLOUT = "Clout"
    TRUST = "Trust"

class IdeologyType(str, Enum):
    CAPITALIST = "Capitalist"
    SHOWMAN = "Showman"
    SUPREMO = "Supremo"
    IDEALIST = "Idealist"

class GamePhase(str, Enum):
    SETUP = "Setup"
    DILEMMA = "Dilemma"
    PASSIVE_INCOME = "Passive Income"
    MAIN_ACTIONS = "Main Actions"
    CLEANUP = "Cleanup"

class VoterState(str, Enum):
    NORMAL = "Normal"
    MAJORITY = "Majority"  # 'S' side
    VOLATILE = "Volatile"
