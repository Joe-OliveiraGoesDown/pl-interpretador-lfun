# Interpretador da Linguagem LFun em Python (PLY)

Trabalho prático de **Processamento de Linguagens** (LESI, IPCA, 2025/26), Grupo 21.

Analisador léxico, analisador sintático, análise semântica e interpretador para uma pequena linguagem funcional (LFun), feitos com **PLY (Python Lex-Yacc)**.

```
fun fat : Int -> Int;
let fat n = if n <= 0 then 1 else n * fat(n - 1);
fat(5);                     -- resultado: 120 tipo: Int

let valor : Int = true;     -- Erro de tipos em 'valor': declarado Int mas a expressão tem tipo Bool
```

## Funcionalidades

- **Analisador léxico** (`lfun_lexer.py`): define os tokens com expressões regulares e reconhece os comentários `--` e `{- ... -}`
- **Gramática LALR** (`lfun_grammar.py`): produz a árvore sintática abstrata (AST)
- **Análise semântica** (`lfun_eval.py`): tabela de símbolos e verificação **estática** de tipos, ou seja, antes de executar
- **Avaliador** (`lfun_eval.py`): interpreta a AST
- Expressões aritméticas e booleanas, definições com `let` (tipadas e únicas), funções com assinatura `fun`, `if-then-else` e `when` com listas de padrões

**Extensões implementadas**
- Tipos **Char** e **String** (`'A'`, `"texto"`) e concatenação com `++`
- **Funções recursivas**, com avaliação *lazy* do `if-then-else`

## Executar

Requer o Python 3.8 ou superior.

```bash
python3 -m venv venv
source venv/bin/activate
pip install ply

cd source
python lfun_main.py ../input/A_expressoes.lf    # expressões
python lfun_main.py ../input/B_definicoes.lf    # let
python lfun_main.py ../input/C_funcoes.lf       # funções
python lfun_main.py ../input/D_condicionais.lf  # if-then-else / when
python lfun_main.py ../input/E1_char_string.lf  # extensão Char/String
python lfun_main.py ../input/E2_recursivas.lf   # extensão recursividade
python lfun_main.py --ast ../input/A_expressoes.lf   # mostra também a AST
python lfun_main.py                             # modo interativo
```

Testes: `python lfun_lexer_test.py` (tokens) e `python lfun_grammar_test.py` (AST).

## Relatório

[Relatório (PDF)](report/relatorio.pdf)

## Revisão de 2026

A análise semântica foi reforçada depois da entrega:

- **Verificação estática de tipos:** antes de cada instrução ser executada, o tipo de cada expressão é inferido. São assim detetados erros em código que não chega a correr, por exemplo `if true then 1 else false` ou casos de um `when` com tipos diferentes.
- **Funções:** o corpo é verificado contra a assinatura `fun` no momento da definição, e não apenas quando a função é chamada.
- **Definições `let`:** são únicas, como pede o enunciado. Redefinir um nome dá erro.
- **Erros léxicos e sintáticos:** são contados e, se existirem, o programa não é executado. Antes, a recuperação de erros chegava a executar partes de instruções inválidas e aparecia "Nó da AST desconhecido: None".
- **Modo interativo:** sai sem erro com Ctrl-D. Os programas só com comentários são aceites. A AST só é mostrada com `--ast`.

O relatório entregue tem 19 páginas; o enunciado definia um máximo de 10.

## Tecnologias

Python · PLY (Lex/Yacc) · gramáticas LALR · AST · análise semântica · interpretadores

## Grupo 21

| Número | Nome |
| --- | --- |
| 16941 | José Oliveira |
| 31516 | José Rebelo |
| 31027 | Fernando Coelho |
