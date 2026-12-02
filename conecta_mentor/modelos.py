"""Conecta Mentor - modelos de dominio (ODS 4 e ODS 10).

As classes seguem o diagrama de classes UML (Figura 2 do PDF).
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from itertools import count

_ids_sessao = count(1)


class StatusSessao(Enum):
    AGENDADA = "Agendada"
    REALIZADA = "Realizada"
    CANCELADA = "Cancelada"


@dataclass(frozen=True)
class Materia:
    """Objeto de valor imutavel."""
    nome: str
    area: str = ""

    def __str__(self) -> str:
        return self.nome


@dataclass(frozen=True)
class Horario:
    """Dia da semana e faixa de horas (ex.: Seg 14h-16h). Imutavel."""
    dia: str
    inicio: int
    fim: int

    def __post_init__(self):
        if not (0 <= self.inicio < self.fim <= 24):
            raise ValueError("Horario invalido: inicio deve ser menor que fim (0 a 24).")

    def sobrepoe(self, outro: "Horario") -> bool:
        return self.dia == outro.dia and self.inicio < outro.fim and outro.inicio < self.fim

    def duracao_horas(self) -> int:
        return self.fim - self.inicio

    def __str__(self) -> str:
        return f"{self.dia} {self.inicio:02d}h-{self.fim:02d}h"


class Avaliacao:
    def __init__(self, nota: int, comentario: str = ""):
        self.__nota = 0
        self.nota = nota  # passa pelo setter (valida 1 a 5)
        self.comentario = comentario

    @property
    def nota(self) -> int:
        return self.__nota

    @nota.setter
    def nota(self, valor: int) -> None:
        if not 1 <= valor <= 5:
            raise ValueError("A nota deve estar entre 1 e 5.")
        self.__nota = int(valor)


# ------------------------------- Pessoas ---------------------------------
class Pessoa(ABC):
    def __init__(self, nome: str, email: str):
        self.__nome = nome
        self.__email = email
        self.__disponibilidade = []

    @property
    def nome(self) -> str:
        return self.__nome

    @property
    def email(self) -> str:
        return self.__email

    @property
    def disponibilidade(self) -> list:
        return list(self.__disponibilidade)  # copia

    def adicionar_disponibilidade(self, h: Horario) -> None:
        self.__disponibilidade.append(h)

    def horarios_em_comum(self, outra: "Pessoa") -> list:
        comuns = []
        for a in self.__disponibilidade:
            for b in outra.disponibilidade:
                if a.sobrepoe(b):
                    comuns.append(Horario(a.dia, max(a.inicio, b.inicio), min(a.fim, b.fim)))
        return comuns

    @abstractmethod
    def descrever(self) -> str:
        """Cada tipo de pessoa descreve seu perfil (polimorfismo)."""


class Mentor(Pessoa):
    def __init__(self, nome: str, email: str, curso: str):
        super().__init__(nome, email)
        self.curso = curso
        self.__materias = []
        self.__avaliacoes = []
        self.__horas_voluntariado = 0

    @property
    def materias(self) -> list:
        return list(self.__materias)

    @property
    def avaliacoes(self) -> list:
        return list(self.__avaliacoes)

    @property
    def horas_voluntariado(self) -> int:
        return self.__horas_voluntariado

    def ensinar(self, materia: Materia) -> None:
        if materia not in self.__materias:
            self.__materias.append(materia)

    def ensina(self, materia: Materia) -> bool:
        return materia in self.__materias

    def registrar_horas(self, h: int) -> None:
        """Unico caminho para aumentar as horas de voluntariado."""
        if h <= 0:
            raise ValueError("As horas devem ser positivas.")
        self.__horas_voluntariado += h

    def receber_avaliacao(self, a: Avaliacao) -> None:
        self.__avaliacoes.append(a)

    def nota_media(self) -> float:
        if not self.__avaliacoes:
            return 0.0
        return sum(a.nota for a in self.__avaliacoes) / len(self.__avaliacoes)

    def descrever(self) -> str:
        materias = ", ".join(m.nome for m in self.__materias) or "-"
        return (f"Mentor {self.nome} ({self.curso}) | ensina: {materias} | "
                f"nota media {self.nota_media():.1f} | {self.__horas_voluntariado} h de voluntariado")


class Mentorado(Pessoa):
    def __init__(self, nome: str, email: str, escola: str, serie: str):
        super().__init__(nome, email)
        self.escola = escola
        self.serie = serie
        self.__dificuldades = []

    @property
    def dificuldades(self) -> list:
        return list(self.__dificuldades)

    def adicionar_dificuldade(self, materia: Materia) -> None:
        if materia not in self.__dificuldades:
            self.__dificuldades.append(materia)

    def descrever(self) -> str:
        dif = ", ".join(m.nome for m in self.__dificuldades) or "-"
        return f"Aluno {self.nome} ({self.serie}, {self.escola}) | dificuldades: {dif}"


# ------------------------------- Sessao ----------------------------------
class Sessao:
    def __init__(self, mentor: Mentor, mentorado: Mentorado, materia: Materia, horario: Horario):
        self.id = next(_ids_sessao)
        self.mentor = mentor
        self.mentorado = mentorado
        self.materia = materia
        self.horario = horario
        self.status = StatusSessao.AGENDADA
        self.avaliacao = None

    def concluir(self) -> None:
        if self.status is not StatusSessao.AGENDADA:
            raise ValueError("So e possivel concluir uma sessao agendada.")
        self.status = StatusSessao.REALIZADA
        self.mentor.registrar_horas(self.horario.duracao_horas())

    def cancelar(self) -> None:
        if self.status is not StatusSessao.AGENDADA:
            raise ValueError("So e possivel cancelar uma sessao agendada.")
        self.status = StatusSessao.CANCELADA

    def avaliar(self, nota: int, comentario: str = "") -> Avaliacao:
        if self.status is not StatusSessao.REALIZADA:
            raise ValueError("A sessao so pode ser avaliada depois de realizada.")
        if self.avaliacao is not None:
            raise ValueError("Esta sessao ja foi avaliada.")
        avaliacao = Avaliacao(nota, comentario)
        self.avaliacao = avaliacao
        self.mentor.receber_avaliacao(avaliacao)
        return avaliacao

    def descricao(self) -> str:
        return (f"Sessao #{self.id}: {self.mentor.nome} e {self.mentorado.nome} | "
                f"{self.materia.nome} | {self.horario} | {self.status.value}")


# ------------------------- Estrategias de match ---------------------------
class EstrategiaMatch(ABC):
    @abstractmethod
    def pontuar(self, mentor: Mentor, mentorado: Mentorado, materia: Materia) -> float:
        """Compatibilidade entre mentor e aluno (0 = incompativel)."""


class MatchPorMateria(EstrategiaMatch):
    def pontuar(self, mentor, mentorado, materia) -> float:
        return 1.0 if mentor.ensina(materia) else 0.0


class MatchPorMateriaEDisponibilidade(EstrategiaMatch):
    def pontuar(self, mentor, mentorado, materia) -> float:
        if not mentor.ensina(materia):
            return 0.0
        comuns = mentor.horarios_em_comum(mentorado)
        if not comuns:
            return 0.0
        horas_comuns = sum(h.duracao_horas() for h in comuns)
        return 10 + horas_comuns + 2 * mentor.nota_media()


# ------------------------------ Plataforma --------------------------------
class PlataformaConectaMentor:
    def __init__(self, estrategia: EstrategiaMatch = None):
        self.__mentores = []
        self.__mentorados = []
        self.__sessoes = []
        self.__estrategia = estrategia or MatchPorMateria()

    @property
    def mentores(self) -> list:
        return list(self.__mentores)

    @property
    def mentorados(self) -> list:
        return list(self.__mentorados)

    @property
    def sessoes(self) -> list:
        return list(self.__sessoes)

    @property
    def estrategia(self) -> EstrategiaMatch:
        return self.__estrategia

    def cadastrar_mentor(self, m: Mentor) -> Mentor:
        self.__mentores.append(m)
        return m

    def cadastrar_mentorado(self, a: Mentorado) -> Mentorado:
        self.__mentorados.append(a)
        return a

    def definir_estrategia(self, e: EstrategiaMatch) -> None:
        self.__estrategia = e  # pode ser trocada em tempo de execucao

    def sugerir_mentores(self, aluno: Mentorado, materia: Materia) -> list:
        """Retorna [(mentor, pontuacao)] do melhor para o pior (so pontuacao > 0)."""
        pontuados = [(m, self.__estrategia.pontuar(m, aluno, materia)) for m in self.__mentores]
        pontuados = [(m, s) for m, s in pontuados if s > 0]
        return sorted(pontuados, key=lambda par: par[1], reverse=True)

    def __ocupado(self, pessoa: Pessoa, horario: Horario) -> bool:
        for s in self.__sessoes:
            if s.status is StatusSessao.AGENDADA and pessoa in (s.mentor, s.mentorado):
                if s.horario.sobrepoe(horario):
                    return True
        return False

    def agendar(self, mentor: Mentor, aluno: Mentorado, materia: Materia) -> Sessao:
        if not mentor.ensina(materia):
            raise ValueError(f"{mentor.nome} nao ensina {materia.nome}.")
        for faixa in mentor.horarios_em_comum(aluno):
            for h in range(faixa.inicio, faixa.fim):  # sessoes de 1 hora
                candidato = Horario(faixa.dia, h, h + 1)
                if not self.__ocupado(mentor, candidato) and not self.__ocupado(aluno, candidato):
                    sessao = Sessao(mentor, aluno, materia, candidato)
                    self.__sessoes.append(sessao)
                    return sessao
        raise ValueError(f"Nao ha horario livre em comum entre {mentor.nome} e {aluno.nome}.")

    def relatorio(self) -> str:
        realizadas = [s for s in self.__sessoes if s.status is StatusSessao.REALIZADA]
        alunos = {s.mentorado.email for s in realizadas}
        horas = sum(s.horario.duracao_horas() for s in realizadas)
        notas = [s.avaliacao.nota for s in realizadas if s.avaliacao]
        media = sum(notas) / len(notas) if notas else 0.0
        return (
            "=== Relatorio de Impacto - Conecta Mentor ===\n"
            f"Alunos atendidos      : {len(alunos)}\n"
            f"Sessoes realizadas    : {len(realizadas)}\n"
            f"Horas de reforco      : {horas}\n"
            f"Satisfacao media      : {media:.1f} / 5"
        )
