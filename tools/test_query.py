 
# Simple ITK Agent Query Test - Final Output Only
import warnings
warnings.filterwarnings('ignore')

import sys
import os
from pathlib import Path

# Ensure project root is in path so itk_agent can be imported when run from tools/
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from itk_agent.agents import Orchestrator
from itk_agent.config import AgentConfig

# ============================================
# CHANGE YOUR QUERY HERE
# ============================================
# QUERY = "I want to find the owner of a business object, and i want the value of object_name property of owning user."
# QUERY = "I want to find the owner of a business object, also i want to gets its export information"
QUERY = "I want to sort by the properties"
# QUERY = "I want to see the value of a property of a business object"
# QUERY = "I want to find the name(property name is :object_name) of a owning user from a business object. assume the Input is the business object's tag, passed into the main function."
# ============================================

config = AgentConfig()
orchestrator = Orchestrator(config)
print(orchestrator.chat(QUERY))
