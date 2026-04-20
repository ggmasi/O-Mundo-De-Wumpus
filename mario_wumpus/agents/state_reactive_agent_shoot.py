from __future__ import annotations

import random
from collections import deque

from .base import BaseAgent
from ..core.actions import Action, ACTION_TO_DIRECTION, Direction
from ..core.models import Percept

class StateReactiveAgentShoot(BaseAgent):

    def __init__(self, seed: int | None = None):
        self.rng = random.Random(seed)
        self.casas_seguras = set()
        self.casas_suspeitas_bowser = set()
        self.casas_inseguras_bowser = set()
        self.casas_inseguras_pocos = set()
        self.casas_suspeitas_pocos = set()
        self.limite_max = None
        self.bowser_vivo = True
        self.tiro_disparado = False
        print("Agente Reativo com Estados que atira!")

    def reset(self) -> None:
        self.casas_seguras.clear()
        self.casas_suspeitas_bowser.clear()
        self.casas_inseguras_bowser.clear()
        self.casas_inseguras_pocos.clear()
        self.casas_suspeitas_pocos.clear()
        self.limite_max = None
        self.bowser_vivo = True
        self.tiro_disparado = False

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
                for v in vizinhos:
                    if v not in pai:
                        # Só podemos caminhar (expandir a busca) se a casa já foi visitada
                        if v in casas_visitadas:
                            pai[v] = atual
                            fila.append(v)
                        # Se não foi visitada, ela só serve se for o destino (alvo)
                        elif v in alvos:
                            pai[v] = atual
                            fila.append(v)


                # if(v not in pai and (v in casas_visitadas or v in alvos)):
                #     pai[v] = atual
                #     fila.append(v)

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

        # se houver grito, então o Bowser foi morto e todas as casas suspeitas e inseguras por conta do Bowser tornam-se seguras caso não sejam suspeitas ou inseguras por conta dos poços também
        if(percept.scream):
            self.bowser_vivo = False

            novas_casas_seguras = (self.casas_inseguras_bowser.union(self.casas_suspeitas_bowser))-self.casas_inseguras_pocos-self.casas_suspeitas_pocos

            self.casas_seguras.update(novas_casas_seguras)
            self.casas_inseguras_bowser.clear()
            self.casas_suspeitas_bowser.clear()
            self.tiro_disparado = False
        elif(self.tiro_disparado):
            # se houve disparo, então as casas na direção do tiro não devem mais ser suspeitas ou inseguras por conta do Bowser
            self.tiro_disparado = False
            direcao = percept.facing

            casasParaExcluir = set()
            if(direcao == Direction.UP):
                for r in range(row-1, -1, -1):
                    casasParaExcluir.add((r, col))
            elif(direcao == Direction.DOWN):
                for r in range(row+1, self.limite_max+1):
                    casasParaExcluir.add((r, col))
            elif(direcao == Direction.LEFT):
                for c in range(col-1, -1, -1):
                    casasParaExcluir.add((row, c))
            elif(direcao == Direction.RIGHT):
                for c in range(col+1, self.limite_max+1):
                    casasParaExcluir.add((row, c))

            self.casas_inseguras_bowser -= casasParaExcluir
            self.casas_suspeitas_bowser -= casasParaExcluir
            
            # se não houver brisa na casa atual, então o vizinho imediato na direção que o tiro foi disparado torna-se uma casa segura
            if(not percept.breeze):
                vizinho_imeditato = None
                if(direcao == Direction.UP): vizinho_imeditato = (row-1, col)
                elif(direcao == Direction.DOWN): vizinho_imeditato = (row+1, col)
                elif(direcao == Direction.LEFT): vizinho_imeditato = (row, col-1)
                elif(direcao == Direction.RIGHT): vizinho_imeditato = (row, col+1)

                if(vizinho_imeditato):
                    self.casas_seguras.add(vizinho_imeditato)

        
        # define o tamanho maximo da matriz
        if(self.limite_max is None):
            self.limite_max = max(row, col)

        # todas as casas já visitadas nao devem ser consideradas suspeitas ou inseguras
        self.casas_suspeitas_bowser = self.casas_suspeitas_bowser-percept.visited
        self.casas_inseguras_bowser = self.casas_inseguras_bowser-percept.visited
        self.casas_suspeitas_pocos = self.casas_suspeitas_pocos-percept.visited
        self.casas_inseguras_pocos = self.casas_inseguras_pocos-percept.visited


        
        # se a casa atual nao percebe fedor nem brisa, todas as casas adjacentes possíveis são seguras e essas casas adjacentes deixam de serem suspeitas
        if(not percept.stink and not percept.breeze):
            adj_pos = self._get_adj_pos(row, col)
            self.casas_seguras.update(adj_pos)
            self.casas_suspeitas_bowser = self.casas_suspeitas_bowser-self.casas_seguras
            self.casas_suspeitas_pocos = self.casas_suspeitas_pocos-self.casas_seguras
        else:
            if(percept.breeze):
                # se há brisa, então as casas adjacentes são suspeitas. Mas dessas casas adjacentes, as que já foram visitadas, são seguras ou inseguras, não devem ser consideradas (pois já foram deduzidas). 
                # das casas suspeitas, se resta apenas uma, então essa casa é insegura. Se há mais de uma, então essas casas são suspeitas
                adj_pos = self._get_adj_pos(row, col)

                # antes de se deduzir uma nova casa insegura, é necessário saber se essa casa já não é justificada por uma casa insegura já conhecida
                perigo_reincidente = len(adj_pos.intersection(self.casas_inseguras_pocos)) > 0

                vizinhos_suspeitos = adj_pos-percept.visited-self.casas_seguras-self.casas_inseguras_pocos

                if not perigo_reincidente and (len(vizinhos_suspeitos) == 1):
                    self.casas_inseguras_pocos.update(vizinhos_suspeitos)
                    self.casas_suspeitas_pocos = self.casas_suspeitas_pocos - self.casas_inseguras_pocos
                else:
                    self.casas_suspeitas_pocos.update(vizinhos_suspeitos)
            if(percept.stink and self.bowser_vivo):
                # se há fedor, então as casas adjacentes são suspeitas. Mas dessas casas adjacentes, as que já foram visitadas, são seguras ou inseguras, não devem ser consideradas (pois já foram deduzidas). 
                # das casas suspeitas, se resta apenas uma, então essa casa é insegura. Se há mais de uma, então essas casas são suspeitas
                adj_pos = self._get_adj_pos(row, col)

                # antes de se deduzir uma nova casa insegura, é necessário saber se essa casa já não é justificada por uma casa insegura já conhecida
                perigo_reincidente = len(adj_pos.intersection(self.casas_inseguras_bowser)) > 0

                vizinhos_suspeitos = adj_pos-percept.visited-self.casas_seguras-self.casas_inseguras_bowser

                # se há apenas uma casa suspeita e ela não é justificada por outra causa já conhecida, deduz-se que essa casas é insegura
                if not perigo_reincidente and (len(vizinhos_suspeitos) == 1):
                    self.casas_inseguras_bowser.update(vizinhos_suspeitos)
                    self.casas_suspeitas_bowser = self.casas_suspeitas_bowser - self.casas_inseguras_bowser
                else: 
                    # se não, as casas são suspeitas
                    self.casas_suspeitas_bowser.update(vizinhos_suspeitos)
                
        
        
          
            
        
        casas_seguras_nao_visitadas = self.casas_seguras-percept.visited
        vizinhos = self._get_adj_pos(row, col) # pega as casas adjacentes
        caminhos_possiveis = casas_seguras_nao_visitadas.intersection(vizinhos) # os caminhos possiveis sao as casas adjacentes que ainda nao foram visitadas

        if(caminhos_possiveis): # se houver casas adjcentes 100% seguras, então escolhe uma aleatoriamente e realiza o movimento
            dest = self.rng.choice(list(caminhos_possiveis))
            return self._andar(row, col, dest, legal_actions)
            
        elif(casas_seguras_nao_visitadas):
            # se não houver casas adjacentes 100% seguras, mas existir casas 100% seguras em outro lugar, realiza uma busca por casas já visitadas até encontrar essa casa segura
            resultadoBFS = self._bfs((row, col), percept.visited, casas_seguras_nao_visitadas)

            if(resultadoBFS is not None):
                return self._andar(row, col, resultadoBFS, legal_actions)
            
        elif(self.bowser_vivo and percept.has_fireball and (self.casas_inseguras_bowser.union(self.casas_suspeitas_bowser))):
            # se não houver casas 100% seguras mas o Bowser ainda estiver vivo e houver casas suspeitas ou inseguras em relação ao Bowser, então dispara em uma dessas casas, após se alinhar (dá prioridade para casa insegura)
            alvos = self.casas_inseguras_bowser if self.casas_inseguras_bowser else self.casas_suspeitas_bowser

            if alvos:
                alvo = list(alvos)[0]
                rowAlvo, colAlvo = alvo
                
                if(rowAlvo == row or colAlvo == col):
                    if rowAlvo < row: acao = Action.AIM_UP
                    elif rowAlvo > row: acao = Action.AIM_DOWN
                    elif colAlvo < col: acao = Action.AIM_LEFT
                    elif colAlvo > col: acao = Action.AIM_RIGHT

                    if(acao in legal_actions):
                        if (percept.facing == ACTION_TO_DIRECTION[acao]):
                            self.tiro_disparado = True
                            return Action.SHOOT
                        else:
                            return acao
                else:
                    casasAlinhar = {(r, c) for r, c in percept.visited if r == rowAlvo or c == colAlvo}

                    passo = self._bfs((row, col), percept.visited, casasAlinhar)
                    if(passo):
                        return self._andar(row, col, passo, legal_actions)

        # agora se não houver nenhuma casa segura e nem seja possível realizar um disparo, escolhe uma casa suspeita aleatória e anda até ela
        casas_suspeitas = self.casas_suspeitas_bowser.union(self.casas_suspeitas_pocos)
        if(casas_suspeitas):
            resultadoBFS = self._bfs((row, col), percept.visited, casas_suspeitas)

            if(resultadoBFS is not None):
                return self._andar(row, col, resultadoBFS, legal_actions)

        
        return Action.WAIT