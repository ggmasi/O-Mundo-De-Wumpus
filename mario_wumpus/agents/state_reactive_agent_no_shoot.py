from __future__ import annotations

import random
from collections import deque

from .base import BaseAgent
from ..core.actions import Action
from ..core.models import Percept

class StateReactiveAgentNoShoot(BaseAgent):

    def __init__(self, seed: int | None = None):
        self.rng = random.Random(seed)
        self.casas_seguras = set()
        self.casas_suspeitas = set()
        self.casas_inseguras = set()
        self.limite_max = None
        print("Agente Reativo com Estados que não atira!")

    def reset(self) -> None:
        self.casas_seguras.clear()
        self.casas_inseguras.clear()
        self.casas_suspeitas.clear()
        self.limite_max = None

    # função para pegar as posições adjacentes ortogonais
    def _get_adj_pos(self, row: int, col: int) -> set[tuple[int, int]]:
        adj = set()
        if row > 0: adj.add((row-1, col))
        if row < self.limite_max: adj.add((row+1, col))
        if col > 0: adj.add((row, col-1))
        if col < self.limite_max: adj.add((row, col+1))
        return adj
    
    # busca em largura para realizar backtracking quando nao houver mais casas 100% seguras
    # roda uma bfs que começa em 'start' e navega apenas pelas casas visitadas, retornando a proxima coordenada para chegar ao alvo mais próximo
    def _bfs(self, 
             start: tuple[int, int], 
             casas_visitadas: frozenset[tuple[int, int]], 
             alvos: set[tuple[int, int]]
             ) -> tuple[int, int] | None:

        fila = deque([start])

        pai = {start: None}

        while fila: 
            atual = fila.popleft()

            # Se chegar e uma casa que é um dos alvos, então acaba a busca
            if(atual in alvos):
                if(atual == start): continue
                # Faz-se o caminho de volta até encontrar o primeiro passo dado
                passo = atual
                while(pai[passo] != start):
                    passo = pai[passo]
                
                return passo
            
            row, col = atual
            vizinhos = self._get_adj_pos(row, col)

            for v in vizinhos:
                # Só é possível visitar casas visitadas ou o alvo desejado
                # E não é possível visitar um nó já visitado pela BFS
                if(v not in pai and (v in casas_visitadas or v in alvos)):
                    pai[v] = atual
                    fila.append(v)

        return None

    # Funcao auxiliar para se movimentar
    def _andar(self, rowAtual, colAtual, dest, legal_actions) -> Action:
        rowDest, colDest = dest
        acao = None
        if(colDest > colAtual): acao = Action.MOVE_RIGHT
        elif(colDest < colAtual): acao = Action.MOVE_LEFT
        elif(rowDest > rowAtual): acao = Action.MOVE_DOWN
        elif(rowDest < rowAtual): acao = Action.MOVE_UP

        return acao if acao in legal_actions else Action.WAIT


    def act(self, percept: Percept, legal_actions: list[Action]) -> Action:
        if percept.glitter:
            return Action.RESCUE

        # pega a coluna e a linha atual do agente
        row, col = percept.position.as_tuple()
        

        if(self.limite_max is None):
            self.limite_max = max(row, col)

        self.casas_suspeitas = self.casas_suspeitas-percept.visited
        self.casas_inseguras = self.casas_inseguras-percept.visited

        # se a casa atual nao percebe fedor nem brisa, todas as casas adjacentes possíveis são seguras e essas casas adjacentes deixam de serem suspeitas
        if(not percept.stink and not percept.breeze):
            adj_pos = self._get_adj_pos(row, col)
            self.casas_seguras.update(adj_pos)
            self.casas_suspeitas = self.casas_suspeitas-self.casas_seguras
        else:  
            # se há fedor ou brisa, então as casas adjacentes são suspeitas. Mas dessas casas adjacentes, as que já foram visitadas, são seguras ou inseguras, não devem ser consideradas (pois já foram deduzidas). 
            # das casas suspeitas, se resta apenas uma, então essa casa é insegura. Se há mais de uma, então essas casas são suspeitas
            adj_pos = self._get_adj_pos(row, col)

            # antes de se deduzir uma nova casa insegura, é necessário saber se essa casa já não é justificada por uma casa insegura já conhecida
            perigo_reincidente = len(adj_pos.intersection(self.casas_inseguras)) > 0

            vizinhos_suspeitos = adj_pos-percept.visited-self.casas_seguras-self.casas_inseguras

            if not perigo_reincidente and (len(vizinhos_suspeitos) == 1):
                self.casas_inseguras.update(vizinhos_suspeitos)
                self.casas_suspeitas = self.casas_suspeitas - self.casas_inseguras
            else:
                self.casas_suspeitas.update(vizinhos_suspeitos)
            
        
        casas_seguras_nao_visitadas = self.casas_seguras-percept.visited
        vizinhos = self._get_adj_pos(row, col) # pega as casas adjacentes
        caminhos_possiveis = casas_seguras_nao_visitadas.intersection(vizinhos) # os caminhos possiveis sao as casas adjacentes que ainda nao foram visitadas

        if(caminhos_possiveis):
            dest = self.rng.choice(list(caminhos_possiveis))
            return self._andar(row, col, dest, legal_actions)
            
        elif(casas_seguras_nao_visitadas):
            resultadoBFS = self._bfs((row, col), percept.visited, casas_seguras_nao_visitadas)

            if(resultadoBFS is not None):
                return self._andar(row, col, resultadoBFS, legal_actions)
            
        elif(self.casas_suspeitas):
            resultadoBFS = self._bfs((row, col), percept.visited, self.casas_suspeitas)

            if(resultadoBFS is not None):
                return self._andar(row, col, resultadoBFS, legal_actions)

        # if legal_actions:
        #     return self.rng.choice(legal_actions)
        
        for c in self.casas_suspeitas:
            print(c)
        return Action.WAIT