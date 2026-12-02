"""Bairro Eficiente - modelos de dominio (ODS 6, 7 e 11).

As classes seguem o diagrama de classes UML (Figura 3 do PDF).
Tarifas e limites sao valores ilustrativos e podem ser ajustados.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date

TARIFA_AGUA_POR_LITRO = 0.008   # R$ por litro (ilustrativo)
TARIFA_ENERGIA_POR_KWH = 0.90   # R$ por kWh (ilustrativo)
LIMITE_VAZAMENTO = 1.5          # 3 dias seguidos acima de 1,5x a media normal
LIMITE_PICO_ENERGIA = 2.0       # 1 dia acima de 2x a media


def _media(valores: list) -> float:
    return sum(valores) / len(valores) if valores else 0.0


@dataclass(frozen=True)
class Leitura:
    """Consumo de um dia. Imutavel e validado."""
    dia: date
    valor: float

    def __post_init__(self):
        if self.valor < 0:
            raise ValueError("O consumo nao pode ser negativo.")


class Meta:
    def __init__(self, limite_mensal: float):
        self.__limite_mensal = 0.0
        self.limite_mensal = limite_mensal  # passa pelo setter (valida)

    @property
    def limite_mensal(self) -> float:
        return self.__limite_mensal

    @limite_mensal.setter
    def limite_mensal(self, valor: float) -> None:
        if valor <= 0:
            raise ValueError("O limite mensal deve ser positivo.")
        self.__limite_mensal = float(valor)

    def percentual_usado(self, consumo: float) -> float:
        return consumo / self.__limite_mensal * 100

    def excedida(self, consumo: float) -> bool:
        return consumo > self.__limite_mensal


@dataclass
class Alerta:
    tipo: str        # VAZAMENTO, PICO ou META
    mensagem: str
    residencia: str
    dia: date

    def __str__(self) -> str:
        return f"[{self.tipo}] {self.residencia} ({self.dia:%d/%m}): {self.mensagem}"


class Morador:
    def __init__(self, nome: str, email: str):
        self.__nome = nome
        self.__email = email

    @property
    def nome(self) -> str:
        return self.__nome

    @property
    def email(self) -> str:
        return self.__email


# ------------------------------ Medidores --------------------------------
class Medidor(ABC):
    def __init__(self, codigo: str):
        self.__codigo = codigo
        self.__leituras = []
        self.__meta = None

    @property
    def codigo(self) -> str:
        return self.__codigo

    @property
    def leituras(self) -> list:
        return list(self.__leituras)  # copia

    @property
    def meta(self):
        return self.__meta

    def registrar_leitura(self, dia: date, valor: float) -> None:
        self.__leituras.append(Leitura(dia, valor))  # Leitura recusa valor negativo

    def consumo_total(self) -> float:
        return sum(l.valor for l in self.__leituras)

    def consumo_medio_diario(self) -> float:
        return _media([l.valor for l in self.__leituras])

    def definir_meta(self, meta: Meta) -> None:
        self.__meta = meta

    def meta_excedida(self) -> bool:
        return self.__meta is not None and self.__meta.excedida(self.consumo_total())

    def _alerta_meta(self, residencia) -> "Alerta | None":
        if not self.meta_excedida():
            return None
        return Alerta(
            "META",
            f"Meta mensal de {self.tipo()} excedida: {self.consumo_total():.0f} {self.unidade()} "
            f"de {self.__meta.limite_mensal:.0f} {self.unidade()}.",
            residencia.endereco, self.__leituras[-1].dia)

    @abstractmethod
    def unidade(self) -> str: ...

    @abstractmethod
    def tipo(self) -> str: ...

    @abstractmethod
    def custo_estimado(self) -> float: ...

    @abstractmethod
    def verificar_anomalia(self, residencia) -> "Alerta | None":
        """Cada medidor aplica sua propria regra (polimorfismo)."""


class MedidorAgua(Medidor):
    def unidade(self) -> str:
        return "L"

    def tipo(self) -> str:
        return "agua"

    def custo_estimado(self) -> float:
        return self.consumo_total() * TARIFA_AGUA_POR_LITRO

    def verificar_anomalia(self, residencia):
        valores = [l.valor for l in self.leituras]
        if len(valores) >= 6:
            base = _media(valores[:-3])
            ultimos = self.leituras[-3:]
            if base > 0 and all(l.valor > LIMITE_VAZAMENTO * base for l in ultimos):
                return Alerta(
                    "VAZAMENTO",
                    f"3 dias seguidos acima do normal ({ultimos[-1].valor:.0f} L/dia contra "
                    f"media de {base:.0f} L/dia). Possivel vazamento.",
                    residencia.endereco, ultimos[-1].dia)
        return self._alerta_meta(residencia)


class MedidorEnergia(Medidor):
    def __init__(self, codigo: str):
        super().__init__(codigo)
        self.__geracao_solar_kwh = 0.0

    @property
    def geracao_solar_kwh(self) -> float:
        return self.__geracao_solar_kwh

    def registrar_geracao_solar(self, kwh: float) -> None:
        if kwh < 0:
            raise ValueError("A geracao solar nao pode ser negativa.")
        self.__geracao_solar_kwh += kwh

    def unidade(self) -> str:
        return "kWh"

    def tipo(self) -> str:
        return "energia"

    def balanco_kwh(self) -> float:
        """Consumo liquido: consumo menos energia solar gerada (minimo 0)."""
        return max(0.0, self.consumo_total() - self.__geracao_solar_kwh)

    def custo_estimado(self) -> float:
        return self.balanco_kwh() * TARIFA_ENERGIA_POR_KWH

    def verificar_anomalia(self, residencia):
        leituras = self.leituras
        if len(leituras) >= 4:
            base = _media([l.valor for l in leituras[:-1]])
            ultima = leituras[-1]
            if base > 0 and ultima.valor > LIMITE_PICO_ENERGIA * base:
                return Alerta(
                    "PICO",
                    f"Consumo de {ultima.valor:.0f} kWh em um dia, mais que o dobro da media "
                    f"({base:.1f} kWh).",
                    residencia.endereco, ultima.dia)
        return self._alerta_meta(residencia)


# ----------------------- Residencia, Bairro, Relatorio --------------------
class Residencia:
    def __init__(self, endereco: str, morador: Morador):
        self.__endereco = endereco
        self.__morador = morador
        self.__medidores = []

    @property
    def endereco(self) -> str:
        return self.__endereco

    @property
    def morador(self) -> Morador:
        return self.__morador

    @property
    def medidores(self) -> list:
        return list(self.__medidores)

    def adicionar_medidor(self, m: Medidor) -> Medidor:
        self.__medidores.append(m)
        return m

    def medidor_do_tipo(self, tipo: str):
        return next((m for m in self.__medidores if m.tipo() == tipo), None)

    def coletar_alertas(self) -> list:
        alertas = []
        for medidor in self.__medidores:
            alerta = medidor.verificar_anomalia(self)  # polimorfismo: nao sabe o tipo
            if alerta is not None:
                alertas.append(alerta)
        return alertas


class Bairro:
    def __init__(self, nome: str):
        self.__nome = nome
        self.__residencias = []

    @property
    def nome(self) -> str:
        return self.__nome

    @property
    def residencias(self) -> list:
        return list(self.__residencias)

    def cadastrar_residencia(self, r: Residencia) -> Residencia:
        self.__residencias.append(r)
        return r

    def alertas_ativos(self) -> list:
        alertas = []
        for r in self.__residencias:
            alertas.extend(r.coletar_alertas())
        return alertas

    def ranking_economia(self, tipo: str) -> list:
        """[(residencia, consumo medio diario)] do que menos para o que mais consome."""
        itens = []
        for r in self.__residencias:
            m = r.medidor_do_tipo(tipo)
            if m is not None and m.leituras:
                itens.append((r, m.consumo_medio_diario()))
        return sorted(itens, key=lambda par: par[1])

    def total_por_tipo(self, tipo: str) -> float:
        return sum(m.consumo_total() for r in self.__residencias
                   for m in [r.medidor_do_tipo(tipo)] if m is not None)


class RelatorioBairro:
    def __init__(self, bairro: Bairro):
        self.__bairro = bairro

    def gerar(self) -> str:
        b = self.__bairro
        solar = sum(m.geracao_solar_kwh for r in b.residencias
                    for m in [r.medidor_do_tipo("energia")] if m is not None)
        linhas = [
            f"=== Relatorio do Bairro {b.nome} ===",
            f"Residencias           : {len(b.residencias)}",
            f"Consumo total de agua : {b.total_por_tipo('agua'):.0f} L",
            f"Consumo total energia : {b.total_por_tipo('energia'):.0f} kWh",
            f"Energia solar gerada  : {solar:.0f} kWh",
            "Ranking de economia de agua (menor consumo medio diario):",
        ]
        for pos, (r, media) in enumerate(b.ranking_economia("agua"), 1):
            linhas.append(f"  {pos}. {r.endereco} - {r.morador.nome}: {media:.0f} L/dia")
        alertas = b.alertas_ativos()
        linhas.append(f"Alertas ativos ({len(alertas)}):")
        linhas.extend(f"  - {a}" for a in alertas)
        return "\n".join(linhas)
