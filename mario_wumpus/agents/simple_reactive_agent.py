from __future__ import annotations

import random

from .base import BaseAgent
from ..core.actions import Action
from ..core.models import Percept

class SimpleReactiveAgent(BaseAgent):
    """
    Agente Reativo Simples.

    - se houver brilho, tenta `RESCUE`;
    - se sentir o fedor e possuir uma bola de fogo, dispara
    - caso contrário, escolhe aleatoriamente entre mover para cima, direita, baixo ou esquerda.
    """


    def __init__(self, seed: int | None = None):
        self.rng = random.Random(seed)
        print("Agente Reativo Simples!")

    def act(self, percept: Percept, legal_actions: list[Action]) -> Action:
        if percept.glitter:
            return Action.RESCUE
        
            
        if(percept.stink and percept.has_fireball):
            return Action.SHOOT

        return self.rng.choice(
            [Action.MOVE_UP, Action.MOVE_RIGHT, Action.MOVE_DOWN, Action.MOVE_LEFT]
        )

