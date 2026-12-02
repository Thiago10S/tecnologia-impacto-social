"""Prato Cheio - menu de console. Execute: python main.py"""
from datetime import date, timedelta

from modelos import (AlimentoNaoPerecivel, AlimentoPerecivel, ONG,
                     PlataformaPratoCheio, Restaurante, reiniciar_ids)


def criar_plataforma_exemplo(hoje: date) -> PlataformaPratoCheio:
    p = PlataformaPratoCheio()
    r1 = Restaurante(1, "Restaurante Sabor da Terra", "contato@sabordaterra.com",
                     "(27) 3333-1111", "12.345.678/0001-90", "Rua das Flores, 100")
    r2 = Restaurante(2, "Padaria Pao Quente", "oi@paoquente.com",
                     "(27) 3333-2222", "98.765.432/0001-10", "Av. Central, 250")
    o1 = ONG(3, "ONG Mesa Solidaria", "mesa@solidaria.org", "(27) 99999-0001",
             capacidade_kg=40, bairros_atendidos=["Centro", "Gloria"])
    o2 = ONG(4, "Instituto Casa Aberta", "contato@casaaberta.org", "(27) 99999-0002",
             capacidade_kg=15, bairros_atendidos=["Itapua"])
    for u in (r1, r2, o1, o2):
        p.cadastrar_usuario(u)

    d1 = r1.criar_doacao([
        AlimentoPerecivel("Arroz com feijao pronto", 12, hoje, refrigerado=True),
        AlimentoPerecivel("Salada", 3, hoje + timedelta(days=1), refrigerado=True),
    ])
    d2 = r2.criar_doacao([
        AlimentoPerecivel("Pao frances", 8, hoje + timedelta(days=2)),
        AlimentoNaoPerecivel("Biscoitos", 5, hoje + timedelta(days=120)),
    ])
    d3 = r1.criar_doacao([AlimentoNaoPerecivel("Arroz (pacotes)", 20, hoje + timedelta(days=200))])
    for d in (d1, d2, d3):
        p.publicar_doacao(d)
    return p


def titulo(texto: str) -> None:
    print("\n" + "=" * 60 + f"\n{texto}\n" + "=" * 60)


def listar(p: PlataformaPratoCheio, hoje: date) -> None:
    disponiveis = p.listar_disponiveis(hoje)
    if not disponiveis:
        print("Nenhuma doacao disponivel.")
    for d in disponiveis:
        print("  " + d.descricao(hoje))


def demonstracao() -> None:
    hoje = date.today()
    reiniciar_ids()
    p = criar_plataforma_exemplo(hoje)
    ong1 = p.usuarios[2]
    ong2 = p.usuarios[3]

    titulo("1) Doacoes disponiveis ordenadas por urgencia (polimorfismo)")
    listar(p, hoje)

    titulo("2) ONG reserva a doacao mais urgente e confirma a retirada")
    primeira = p.listar_disponiveis(hoje)[0]
    reserva = p.reservar(ong1, primeira.id, hoje)
    print(f"  {ong1.nome} reservou a doacao #{primeira.id}. Codigo: {reserva.codigo_retirada}")
    p.confirmar_retirada(reserva.codigo_retirada)
    print(f"  Retirada confirmada. Status: {primeira.status.value}")

    titulo("3) Regras de negocio recusando operacoes invalidas")
    try:
        p.reservar(ong2, primeira.id, hoje)
    except ValueError as erro:
        print(f"  Reserva repetida recusada: {erro}")
    grande = [d for d in p.listar_disponiveis(hoje) if d.peso_total_kg(hoje) > ong2.capacidade_restante_kg()]
    if grande:
        try:
            p.reservar(ong2, grande[0].id, hoje)
        except ValueError as erro:
            print(f"  Capacidade excedida recusada: {erro}")

    titulo("4) Outra reserva e relatorio de impacto")
    restantes = [d for d in p.listar_disponiveis(hoje) if ong2.pode_receber(d.peso_total_kg(hoje))]
    if restantes:
        r2 = p.reservar(ong2, restantes[0].id, hoje)
        p.confirmar_retirada(r2.codigo_retirada)
        print(f"  {ong2.nome} retirou a doacao #{restantes[0].id} (codigo {r2.codigo_retirada}).")
    print(p.relatorio().gerar())


def ler_numero(msg: str, tipo=float):
    while True:
        try:
            return tipo(input(msg).replace(",", "."))
        except ValueError:
            print("  Valor invalido, tente de novo.")


def escolher(msg: str, opcoes: list):
    for i, o in enumerate(opcoes, 1):
        print(f"  {i}) {o.nome}")
    while True:
        n = ler_numero(msg, int)
        if 1 <= n <= len(opcoes):
            return opcoes[n - 1]
        print("  Opcao fora da lista.")


def cadastrar_doacao(p: PlataformaPratoCheio, hoje: date) -> None:
    restaurantes = [u for u in p.usuarios if u.tipo() == "Restaurante"]
    rest = escolher("Restaurante: ", restaurantes)
    itens = []
    while True:
        nome = input("Nome do item (vazio para terminar): ").strip()
        if not nome:
            break
        try:
            kg = ler_numero("  Quantidade (kg): ")
            dias = ler_numero("  Dias ate vencer: ", int)
            perecivel = input("  Perecivel? (s/n): ").strip().lower() == "s"
            classe = AlimentoPerecivel if perecivel else AlimentoNaoPerecivel
            itens.append(classe(nome, kg, hoje + timedelta(days=dias)))
        except ValueError as erro:
            print(f"  Erro: {erro}")
    if itens:
        d = rest.criar_doacao(itens)
        p.publicar_doacao(d)
        print(f"Doacao #{d.id} publicada.")
    else:
        print("Nenhum item informado.")


def menu() -> None:
    hoje = date.today()
    p = criar_plataforma_exemplo(hoje)
    ongs = [u for u in p.usuarios if u.tipo() == "ONG"]
    while True:
        titulo("PRATO CHEIO - ODS 2 e 12")
        print("1) Demonstracao automatica\n2) Cadastrar doacao\n3) Listar disponiveis\n"
              "4) Reservar doacao\n5) Confirmar retirada\n6) Ver relatorio\n0) Sair")
        op = input("Escolha: ").strip()
        try:
            if op == "1":
                demonstracao()
            elif op == "2":
                cadastrar_doacao(p, hoje)
            elif op == "3":
                listar(p, hoje)
            elif op == "4":
                ong = escolher("ONG: ", ongs)
                listar(p, hoje)
                r = p.reservar(ong, ler_numero("Numero da doacao: ", int), hoje)
                print(f"Reservado! Codigo de retirada: {r.codigo_retirada}")
            elif op == "5":
                r = p.confirmar_retirada(input("Codigo de retirada: "))
                print(f"Retirada confirmada para {r.ong.nome}.")
            elif op == "6":
                print(p.relatorio().gerar())
            elif op == "0":
                print("Ate logo!")
                break
            else:
                print("Opcao invalida.")
        except ValueError as erro:
            print(f"Nao foi possivel concluir: {erro}")


if __name__ == "__main__":
    menu()
