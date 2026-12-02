# Tecnologia para o Impacto Social

Trabalho prático de **Programação Orientada a Objetos**, Disciplina Curricular Extensionista Mista (DCEM).

- **Aluno:** Thiago Santos Marins Rauta
- **Matrícula:** 26210172

Três protótipos de software em **Python** que aplicam os pilares da POO (abstração, herança, polimorfismo e encapsulamento) a problemas reais, alinhados aos Objetivos de Desenvolvimento Sustentável (ODS) da ONU. Os diagramas de classes UML estão no PDF da entrega.

| Pasta | Solução | ODS | Problema |
|---|---|---|---|
| `prato_cheio/` | Prato Cheio | 2 e 12 | Desperdício de comida em restaurantes enquanto ONGs precisam de alimento |
| `conecta_mentor/` | Conecta Mentor | 4 e 10 | Alunos de escola pública sem acesso a reforço escolar |
| `bairro_eficiente/` | Bairro Eficiente | 6, 7 e 11 | Desperdício e falta de visibilidade do consumo de água e energia |

## Como executar

Requisitos: **Python 3.10 ou superior**. Não é preciso instalar nenhuma biblioteca.

```bash
cd prato_cheio        # ou conecta_mentor, ou bairro_eficiente
python main.py        # no menu, a opção 1 roda a demonstração automática
```

Em alguns sistemas o comando é `python3 main.py`.

Cada pasta tem dois arquivos:
- `modelos.py`: as classes do domínio, idênticas ao diagrama UML.
- `main.py`: menu de console e demonstração automática.

## Resumo das soluções

### 1. Prato Cheio
Restaurantes cadastram excedentes de comida; ONGs reservam e retiram com um código. As doações são listadas por urgência (o que vence primeiro aparece antes) e o sistema gera um relatório com quilos salvos, refeições equivalentes e CO2 evitado (estimativa didática).
- **Herança:** `Restaurante` e `ONG` herdam de `Usuario`; `AlimentoPerecivel` e `AlimentoNaoPerecivel` herdam de `Alimento`.
- **Polimorfismo:** `Alimento.calcular_prioridade()` e `Usuario.tipo()`.
- **Encapsulamento:** atributos privados, setter que valida a quantidade e capacidade da ONG protegida por `registrar_recebimento()`.

### 2. Conecta Mentor
Universitários voluntários (mentores) são ligados a alunos de escola pública (mentorados) por matéria e horário em comum. O sistema agenda sessões sem conflito, registra horas de voluntariado, coleta avaliações e gera relatório de impacto.
- **Herança:** `Mentor` e `Mentorado` herdam de `Pessoa`; as estratégias de match herdam de `EstrategiaMatch`.
- **Polimorfismo:** `EstrategiaMatch.pontuar()` (padrão Strategy, trocável em tempo de execução) e `Pessoa.descrever()`.
- **Encapsulamento:** horas de voluntariado só aumentam por `registrar_horas()`; `Avaliacao` valida a nota de 1 a 5.

### 3. Bairro Eficiente
Moradores registram o consumo diário de água e energia; cada medidor detecta anomalias com sua própria regra (vazamento de água, pico de energia, meta excedida). O bairro gera ranking de economia e relatório comunitário, considerando a energia solar gerada.
- **Herança:** `MedidorAgua` e `MedidorEnergia` herdam de `Medidor`.
- **Polimorfismo:** `verificar_anomalia()` e `custo_estimado()`; `Residencia.coletar_alertas()` não sabe o tipo de cada medidor.
- **Encapsulamento:** leituras imutáveis e validadas, `Meta` com limite validado, listas internas devolvidas como cópia.

## Uso de IA

O código-base foi gerado com auxílio de ferramenta de IA (Claude), como permitido no enunciado, e revisado para ser explicado no vídeo.
