"""Prato Cheio - modelos de dominio (ODS 2 e ODS 12).

As classes seguem o diagrama de classes UML (Figura 1 do PDF).
"""
from abc import ABC, abstractmethod
from datetime import date
from enum import Enum
from itertools import count

_ids_doacao = count(1)
_ids_reserva = count(1)

KG_POR_REFEICAO = 0.5   # estimativa didatica: 1 refeicao ~ 500 g
FATOR_CO2_POR_KG = 2.5  # estimativa didatica: kg de CO2 evitado por kg de comida


def reiniciar_ids() -> None:
    """Reinicia os contadores (usado pela demonstracao automatica)."""
    global _ids_doacao, _ids_reserva
    _ids_doacao = count(1)
    _ids_reserva = count(1)


class StatusDoacao(Enum):
    DISPONIVEL = "Disponivel"
    RESERVADA = "Reservada"
    RETIRADA = "Retirada"


# ----------------------------- Alimentos ---------------------------------
class Alimento(ABC):
    """Item doado. Classe abstrata: cada tipo calcula sua prioridade."""

    def __init__(self, nome: str, quantidade_kg: float, validade: date):
        self.__nome = nome
        self.__validade = validade
        self.__quantidade_kg = 0.0
        self.quantidade_kg = quantidade_kg  # passa pelo setter (valida)

    @property
    def nome(self) -> str:
        return self.__nome

    @property
    def validade(self) -> date:
        return self.__validade

    @property
    def quantidade_kg(self) -> float:
        return self.__quantidade_kg

    @quantidade_kg.setter
    def quantidade_kg(self, valor: float) -> None:
        if valor <= 0:
            raise ValueError("A quantidade em kg deve ser maior que zero.")
        self.__quantidade_kg = float(valor)

    def dias_para_vencer(self, hoje: date) -> int:
        return (self.__validade - hoje).days

    def esta_vencido(self, hoje: date) -> bool:
        return self.dias_para_vencer(hoje) < 0

    @abstractmethod
    def calcular_prioridade(self, hoje: date) -> int:
        """Quanto maior o numero, mais urgente a retirada."""

    def descricao(self) -> str:
        return f"{self.nome} ({self.quantidade_kg:g} kg, validade {self.validade:%d/%m/%Y})"


class AlimentoPerecivel(Alimento):
    def __init__(self, nome, quantidade_kg, validade, refrigerado: bool = False):
        super().__init__(nome, quantidade_kg, validade)
        self.refrigerado = refrigerado

    def calcular_prioridade(self, hoje: date) -> int:
        if self.esta_vencido(hoje):
            return 0
        # cai rapido: 100 (vence hoje) ... 10 (4 dias ou mais)
        return max(10, 100 - 25 * self.dias_para_vencer(hoje))


class AlimentoNaoPerecivel(Alimento):
    def calcular_prioridade(self, hoje: date) -> int:
        if self.esta_vencido(hoje):
            return 0
        # validade longa: prioridade baixa
        return max(1, 20 - self.dias_para_vencer(hoje) // 30)


# ------------------------------ Usuarios ---------------------------------
class Usuario(ABC):
    def __init__(self, id: int, nome: str, email: str, telefone: str):
        self.__id = id
        self.__nome = nome
        self.__email = email
        self.__telefone = telefone

    @property
    def id(self) -> int:
        return self.__id

    @property
    def nome(self) -> str:
        return self.__nome

    @property
    def email(self) -> str:
        return self.__email

    @property
    def telefone(self) -> str:
        return self.__telefone

    @abstractmethod
    def tipo(self) -> str:
        """Tipo de usuario (polimorfismo)."""

    def resumo(self) -> str:
        return f"[{self.tipo()}] #{self.id} {self.nome} - {self.email} - {self.telefone}"


class Restaurante(Usuario):
    def __init__(self, id, nome, email, telefone, cnpj: str, endereco: str):
        super().__init__(id, nome, email, telefone)
        self.__cnpj = cnpj
        self.__endereco = endereco
        self._doacoes = []  # protegido (#) no diagrama

    @property
    def cnpj(self) -> str:
        return self.__cnpj

    @property
    def endereco(self) -> str:
        return self.__endereco

    @property
    def doacoes(self) -> list:
        return list(self._doacoes)  # copia: protege a lista interna

    def tipo(self) -> str:
        return "Restaurante"

    def criar_doacao(self, itens: list) -> "Doacao":
        doacao = Doacao(self, itens)
        self._doacoes.append(doacao)
        return doacao


class ONG(Usuario):
    def __init__(self, id, nome, email, telefone, capacidade_kg: float, bairros_atendidos: list):
        super().__init__(id, nome, email, telefone)
        self.__capacidade_kg = float(capacidade_kg)
        self.__bairros_atendidos = list(bairros_atendidos)
        self.__recebido_kg = 0.0

    @property
    def capacidade_kg(self) -> float:
        return self.__capacidade_kg

    @property
    def bairros_atendidos(self) -> list:
        return list(self.__bairros_atendidos)

    @property
    def recebido_kg(self) -> float:
        return self.__recebido_kg

    def tipo(self) -> str:
        return "ONG"

    def capacidade_restante_kg(self) -> float:
        return self.__capacidade_kg - self.__recebido_kg

    def pode_receber(self, kg: float) -> bool:
        return 0 < kg <= self.capacidade_restante_kg()

    def registrar_recebimento(self, kg: float) -> None:
        """Unico caminho para alterar o recebido; respeita a capacidade."""
        if not self.pode_receber(kg):
            raise ValueError(
                f"{self.nome} nao tem capacidade para {kg:g} kg "
                f"(restam {self.capacidade_restante_kg():g} kg)."
            )
        self.__recebido_kg += kg


# ------------------------- Doacao, Reserva, Relatorio ---------------------
class Doacao:
    def __init__(self, restaurante: Restaurante, itens: list = None):
        self.id = next(_ids_doacao)
        self.status = StatusDoacao.DISPONIVEL
        self.restaurante = restaurante
        self._itens = list(itens or [])  # protegido (#) no diagrama

    def adicionar_item(self, item: Alimento) -> None:
        self._itens.append(item)

    def itens_validos(self, hoje: date) -> list:
        return [i for i in self._itens if not i.esta_vencido(hoje)]

    def peso_total_kg(self, hoje: date) -> float:
        return sum(i.quantidade_kg for i in self.itens_validos(hoje))

    def prioridade(self, hoje: date) -> int:
        # POLIMORFISMO: chama calcular_prioridade sem saber o tipo concreto
        return max((i.calcular_prioridade(hoje) for i in self.itens_validos(hoje)), default=0)

    def descricao(self, hoje: date) -> str:
        itens = "; ".join(i.descricao() for i in self.itens_validos(hoje))
        return (f"Doacao #{self.id} de {self.restaurante.nome} | "
                f"{self.peso_total_kg(hoje):g} kg | prioridade {self.prioridade(hoje)} | "
                f"{self.status.value}\n      Itens: {itens}")


class Reserva:
    def __init__(self, ong: ONG, doacao: Doacao, data: date):
        self.id = next(_ids_reserva)
        self.ong = ong
        self.doacao = doacao
        self.data = data
        self.codigo_retirada = f"PC-{self.id:04d}"
        self.confirmada = False

    def confirmar_retirada(self) -> None:
        if self.confirmada:
            raise ValueError("Retirada ja confirmada.")
        self.confirmada = True
        self.doacao.status = StatusDoacao.RETIRADA


class RelatorioImpacto:
    def __init__(self, reservas: list):
        self.__reservas = [r for r in reservas if r.confirmada]

    def total_kg(self) -> float:
        return sum(r.doacao.peso_total_kg(r.data) for r in self.__reservas)

    def refeicoes_equivalentes(self) -> int:
        return int(self.total_kg() / KG_POR_REFEICAO)

    def co2_evitado_kg(self) -> float:
        return self.total_kg() * FATOR_CO2_POR_KG

    def gerar(self) -> str:
        return (
            "=== Relatorio de Impacto - Prato Cheio ===\n"
            f"Retiradas confirmadas : {len(self.__reservas)}\n"
            f"Alimento salvo        : {self.total_kg():g} kg\n"
            f"Refeicoes equivalentes: {self.refeicoes_equivalentes()}\n"
            f"CO2 evitado (estimado): {self.co2_evitado_kg():.1f} kg"
        )


# ------------------------------ Plataforma --------------------------------
class PlataformaPratoCheio:
    def __init__(self):
        self.__usuarios = []
        self.__doacoes = []
        self.__reservas = []

    @property
    def usuarios(self) -> list:
        return list(self.__usuarios)

    @property
    def doacoes(self) -> list:
        return list(self.__doacoes)

    @property
    def reservas(self) -> list:
        return list(self.__reservas)

    def cadastrar_usuario(self, usuario: Usuario) -> Usuario:
        self.__usuarios.append(usuario)
        return usuario

    def publicar_doacao(self, doacao: Doacao) -> None:
        if doacao not in self.__doacoes:
            self.__doacoes.append(doacao)

    def listar_disponiveis(self, hoje: date = None) -> list:
        hoje = hoje or date.today()
        disponiveis = [d for d in self.__doacoes
                       if d.status is StatusDoacao.DISPONIVEL and d.peso_total_kg(hoje) > 0]
        # mais urgente primeiro (usa polimorfismo via Doacao.prioridade)
        return sorted(disponiveis, key=lambda d: (-d.prioridade(hoje), d.id))

    def reservar(self, ong: ONG, doacao_id: int, hoje: date = None) -> Reserva:
        hoje = hoje or date.today()
        doacao = next((d for d in self.__doacoes if d.id == doacao_id), None)
        if doacao is None:
            raise ValueError(f"Doacao #{doacao_id} nao encontrada.")
        if doacao.status is not StatusDoacao.DISPONIVEL:
            raise ValueError(f"Doacao #{doacao_id} nao esta disponivel ({doacao.status.value}).")
        peso = doacao.peso_total_kg(hoje)
        if peso <= 0:
            raise ValueError(f"Doacao #{doacao_id} nao tem itens dentro da validade.")
        ong.registrar_recebimento(peso)  # levanta erro se passar da capacidade
        reserva = Reserva(ong, doacao, hoje)
        doacao.status = StatusDoacao.RESERVADA
        self.__reservas.append(reserva)
        return reserva

    def confirmar_retirada(self, codigo: str) -> Reserva:
        reserva = next((r for r in self.__reservas if r.codigo_retirada == codigo.strip().upper()), None)
        if reserva is None:
            raise ValueError("Codigo de retirada invalido.")
        reserva.confirmar_retirada()
        return reserva

    def relatorio(self) -> RelatorioImpacto:
        return RelatorioImpacto(self.__reservas)
