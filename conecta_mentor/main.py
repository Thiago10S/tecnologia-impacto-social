"""Conecta Mentor - menu de console. Execute: python main.py"""
from modelos import (Horario, Materia, Mentor, Mentorado, MatchPorMateria,
                     MatchPorMateriaEDisponibilidade, PlataformaConectaMentor,
                     StatusSessao)

MATEMATICA = Materia("Matematica", "Exatas")
FISICA = Materia("Fisica", "Exatas")
PORTUGUES = Materia("Portugues", "Linguagens")
MATERIAS = [MATEMATICA, FISICA, PORTUGUES]


def criar_plataforma_exemplo() -> PlataformaConectaMentor:
    p = PlataformaConectaMentor()

    bruno = Mentor("Bruno Lima", "bruno@univ.edu", "Engenharia Civil")
    bruno.ensinar(MATEMATICA)
    bruno.adicionar_disponibilidade(Horario("Seg", 14, 15))

    ana = Mentor("Ana Souza", "ana@univ.edu", "Matematica")
    ana.ensinar(MATEMATICA)
    ana.ensinar(FISICA)
    ana.adicionar_disponibilidade(Horario("Seg", 14, 16))
    ana.adicionar_disponibilidade(Horario("Qua", 10, 12))

    carla = Mentor("Carla Dias", "carla@univ.edu", "Letras")
    carla.ensinar(PORTUGUES)
    carla.adicionar_disponibilidade(Horario("Ter", 9, 11))

    lucas = Mentorado("Lucas Prado", "lucas@escola.gov", "E.E. Maria Ortiz", "9o ano")
    lucas.adicionar_dificuldade(MATEMATICA)
    lucas.adicionar_disponibilidade(Horario("Seg", 14, 16))

    marina = Mentorado("Marina Reis", "marina@escola.gov", "E.E. Maria Ortiz", "1o ano EM")
    marina.adicionar_dificuldade(MATEMATICA)
    marina.adicionar_disponibilidade(Horario("Seg", 14, 15))

    for m in (bruno, ana, carla):
        p.cadastrar_mentor(m)
    for a in (lucas, marina):
        p.cadastrar_mentorado(a)
    return p


def titulo(texto: str) -> None:
    print("\n" + "=" * 60 + f"\n{texto}\n" + "=" * 60)


def mostrar_sugestoes(p, aluno, materia) -> None:
    nome_est = type(p.estrategia).__name__
    print(f"  Estrategia atual: {nome_est}")
    sugestoes = p.sugerir_mentores(aluno, materia)
    if not sugestoes:
        print("  Nenhum mentor compativel.")
    for mentor, pontos in sugestoes:
        print(f"   - {mentor.nome}: {pontos:.1f} pontos")


def demonstracao() -> None:
    p = criar_plataforma_exemplo()
    bruno, ana, carla = p.mentores
    lucas, marina = p.mentorados

    titulo("1) Perfis (polimorfismo de descrever)")
    for pessoa in p.mentores + p.mentorados:
        print("  " + pessoa.descrever())

    titulo("2) Sugestao de mentores de Matematica para o Lucas")
    mostrar_sugestoes(p, lucas, MATEMATICA)
    p.definir_estrategia(MatchPorMateriaEDisponibilidade())
    print("  -> Troca de estrategia em tempo de execucao:")
    mostrar_sugestoes(p, lucas, MATEMATICA)

    titulo("3) Agendamento sem conflito de horario")
    s1 = p.agendar(ana, lucas, MATEMATICA)
    print("  " + s1.descricao())
    try:
        p.agendar(ana, marina, MATEMATICA)
    except ValueError as erro:
        print(f"  Recusado: {erro}")
        print("  Marina e encaminhada a outro mentor...")
        s2 = p.agendar(bruno, marina, MATEMATICA)
        print("  " + s2.descricao())

    titulo("4) Conclusao, avaliacao e relatorio de impacto")
    s1.concluir()
    s1.avaliar(5, "Explicou muito bem!")
    print("  " + s1.descricao())
    print("  " + ana.descrever())
    print(p.relatorio())


def ler_int(msg: str) -> int:
    while True:
        try:
            return int(input(msg))
        except ValueError:
            print("  Digite um numero inteiro.")


def escolher(msg: str, opcoes: list, rotulo=lambda o: o.nome):
    for i, o in enumerate(opcoes, 1):
        print(f"  {i}) {rotulo(o)}")
    while True:
        n = ler_int(msg)
        if 1 <= n <= len(opcoes):
            return opcoes[n - 1]
        print("  Opcao fora da lista.")


def menu() -> None:
    p = criar_plataforma_exemplo()
    while True:
        titulo("CONECTA MENTOR - ODS 4 e 10")
        print("1) Demonstracao automatica\n2) Listar perfis\n3) Sugerir mentores\n"
              "4) Agendar sessao\n5) Concluir e avaliar sessao\n6) Trocar estrategia de match\n"
              "7) Ver relatorio\n0) Sair")
        op = input("Escolha: ").strip()
        try:
            if op == "1":
                demonstracao()
            elif op == "2":
                for pessoa in p.mentores + p.mentorados:
                    print("  " + pessoa.descrever())
            elif op == "3":
                aluno = escolher("Aluno: ", p.mentorados)
                materia = escolher("Materia: ", MATERIAS)
                mostrar_sugestoes(p, aluno, materia)
            elif op == "4":
                aluno = escolher("Aluno: ", p.mentorados)
                materia = escolher("Materia: ", MATERIAS)
                mentor = escolher("Mentor: ", p.mentores)
                print("  " + p.agendar(mentor, aluno, materia).descricao())
            elif op == "5":
                agendadas = [s for s in p.sessoes if s.status is StatusSessao.AGENDADA]
                if not agendadas:
                    print("  Nenhuma sessao agendada.")
                    continue
                s = escolher("Sessao: ", agendadas, lambda x: x.descricao())
                s.concluir()
                nota = ler_int("Nota do aluno (1 a 5): ")
                s.avaliar(nota, input("Comentario: "))
                print("  Sessao concluida e avaliada.")
            elif op == "6":
                print("  1) So materia   2) Materia + horario + nota")
                if ler_int("Estrategia: ") == 1:
                    p.definir_estrategia(MatchPorMateria())
                else:
                    p.definir_estrategia(MatchPorMateriaEDisponibilidade())
                print(f"  Estrategia atual: {type(p.estrategia).__name__}")
            elif op == "7":
                print(p.relatorio())
            elif op == "0":
                print("Ate logo!")
                break
            else:
                print("Opcao invalida.")
        except ValueError as erro:
            print(f"Nao foi possivel concluir: {erro}")


if __name__ == "__main__":
    menu()
