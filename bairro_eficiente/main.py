"""Bairro Eficiente - menu de console. Execute: python main.py"""
from datetime import date, timedelta

from modelos import (Bairro, MedidorAgua, MedidorEnergia, Meta, Morador,
                     RelatorioBairro, Residencia)


def _residencia(endereco, morador, agua, energia, solar=0.0, meta_agua=None, inicio=None):
    r = Residencia(endereco, morador)
    sufixo = endereco.replace("Rua ", "").replace(",", "").replace(" ", "").upper()
    ma = r.adicionar_medidor(MedidorAgua(f"AG-{sufixo}"))
    me = r.adicionar_medidor(MedidorEnergia(f"EN-{sufixo}"))
    for i, (a, e) in enumerate(zip(agua, energia)):
        dia = inicio + timedelta(days=i)
        ma.registrar_leitura(dia, a)
        me.registrar_leitura(dia, e)
    if solar:
        me.registrar_geracao_solar(solar)
    if meta_agua:
        ma.definir_meta(Meta(meta_agua))
    return r


def criar_bairro_exemplo() -> Bairro:
    inicio = date.today() - timedelta(days=9)
    b = Bairro("Jardim Esperanca")
    # Maria: consumo de agua dispara nos 3 ultimos dias (possivel vazamento)
    b.cadastrar_residencia(_residencia(
        "Rua A, 10", Morador("Maria Silva", "maria@email.com"),
        agua=[150] * 7 + [320, 330, 340], energia=[8, 9, 8, 9, 8, 9, 8, 9, 8, 9],
        inicio=inicio))
    # Joao: pico de energia no ultimo dia e meta de agua excedida
    b.cadastrar_residencia(_residencia(
        "Rua B, 22", Morador("Joao Pereira", "joao@email.com"),
        agua=[130] * 10, energia=[9, 8, 9, 10, 9, 8, 9, 10, 9, 24],
        meta_agua=1000, inicio=inicio))
    # Carla: consumo baixo e energia solar
    b.cadastrar_residencia(_residencia(
        "Rua C, 35", Morador("Carla Mendes", "carla@email.com"),
        agua=[100] * 10, energia=[6] * 10, solar=20, inicio=inicio))
    return b


def titulo(texto: str) -> None:
    print("\n" + "=" * 60 + f"\n{texto}\n" + "=" * 60)


def listar_residencias(b: Bairro) -> None:
    for r in b.residencias:
        print(f"  {r.endereco} - {r.morador.nome}")
        for m in r.medidores:
            print(f"     {m.tipo():8s} {m.codigo}: {m.consumo_total():.0f} {m.unidade()} "
                  f"({len(m.leituras)} leituras) | custo estimado R$ {m.custo_estimado():.2f}")


def mostrar_alertas(b: Bairro) -> None:
    alertas = b.alertas_ativos()
    if not alertas:
        print("  Nenhum alerta ativo.")
    for a in alertas:
        print(f"  {a}")


def mostrar_ranking(b: Bairro) -> None:
    for tipo in ("agua", "energia"):
        print(f"  Ranking de economia - {tipo}:")
        for pos, (r, media) in enumerate(b.ranking_economia(tipo), 1):
            print(f"    {pos}. {r.endereco} ({r.morador.nome}): {media:.1f} por dia")


def demonstracao() -> None:
    b = criar_bairro_exemplo()
    titulo("1) Residencias, leituras e custo estimado")
    listar_residencias(b)
    titulo("2) Alertas gerados de forma polimorfica")
    mostrar_alertas(b)
    titulo("3) Ranking de economia do bairro")
    mostrar_ranking(b)
    titulo("4) Relatorio do bairro")
    print(RelatorioBairro(b).gerar())


def ler_numero(msg: str, tipo=float):
    while True:
        try:
            return tipo(input(msg).replace(",", "."))
        except ValueError:
            print("  Valor invalido, tente de novo.")


def registrar_leitura(b: Bairro) -> None:
    residencias = b.residencias
    for i, r in enumerate(residencias, 1):
        print(f"  {i}) {r.endereco} - {r.morador.nome}")
    r = residencias[ler_numero("Residencia: ", int) - 1]
    tipo = "agua" if input("Medidor (a = agua, e = energia): ").strip().lower() == "a" else "energia"
    medidor = r.medidor_do_tipo(tipo)
    ultimo = medidor.leituras[-1].dia if medidor.leituras else date.today() - timedelta(days=1)
    valor = ler_numero(f"Consumo do dia em {medidor.unidade()}: ")
    medidor.registrar_leitura(ultimo + timedelta(days=1), valor)  # recusa negativo
    print("  Leitura registrada.")
    alerta = medidor.verificar_anomalia(r)
    if alerta:
        print(f"  ATENCAO: {alerta}")


def menu() -> None:
    b = criar_bairro_exemplo()
    while True:
        titulo("BAIRRO EFICIENTE - ODS 6, 7 e 11")
        print("1) Demonstracao automatica\n2) Listar residencias\n3) Registrar leitura do dia\n"
              "4) Ver alertas\n5) Ver ranking\n6) Ver relatorio do bairro\n0) Sair")
        op = input("Escolha: ").strip()
        try:
            if op == "1":
                demonstracao()
            elif op == "2":
                listar_residencias(b)
            elif op == "3":
                registrar_leitura(b)
            elif op == "4":
                mostrar_alertas(b)
            elif op == "5":
                mostrar_ranking(b)
            elif op == "6":
                print(RelatorioBairro(b).gerar())
            elif op == "0":
                print("Ate logo!")
                break
            else:
                print("Opcao invalida.")
        except (ValueError, IndexError) as erro:
            print(f"Nao foi possivel concluir: {erro}")


if __name__ == "__main__":
    menu()
