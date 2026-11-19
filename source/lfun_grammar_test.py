# lfun_grammar_test.py  —  Testes do analisador sintático da linguagem LFun
# Estrutura idêntica ao arith_grammar_test.py das aulas
from lfun_grammar import LFunGrammar
from pprint import PrettyPrinter

pp = PrettyPrinter(sort_dicts=False)

ag = LFunGrammar()
ag.build()

exemplos = [
    # --- A. Expressões aritméticas ---
    "3 + 4;",
    "10 - 2 * 3;",
    "(8 + 2) * 5;",

    # --- A. Expressões booleanas ---
    "3 < 5;",
    "10 == 7;",
    "(4 + 1) == 5;",
    "not true;",
    "true && false;",
    "true || false;",

    # --- B. Definições com let ---
    "let base : Int = 10;",
    "let ativo : Bool = true;",
    "let largura : Int = 8; let altura : Int = 5; let area : Int = largura * altura;",

    # --- C. Funções ---
    "fun inc : Int -> Int; let inc x = x + 1; inc(5);",
    "fun dobro : Int -> Int; let dobro n = n * 2; dobro(7);",
    "fun ePositivo : Int -> Bool; let ePositivo n = n > 0; ePositivo(3); ePositivo(-2);",

    # --- D. Condicional if-then-else ---
    "fun absoluto : Int -> Int; let absoluto n = if n < 0 then 0 - n else n; absoluto(-5); absoluto(8);",

    # --- D. Seleção de casos when ---
    """fun eZero : Int -> Bool;
    let eZero n =
      when (n) is
        0 -> true;
        _ -> false;
      end;
    eZero(0); eZero(3);""",

    """fun boolToInt : Bool -> Int;
    let boolToInt b =
      when b is
        true  -> 1;
        false -> 0;
      end;
    boolToInt(true); boolToInt(false);""",

    # --- F. Extensão: Char e String ---
    "let c : Char = 'A'; c;",
    'let s : String = "ola"; s;',
    '"Processamento" ++ " de " ++ "Linguagens";',
    "'o' ++ 'k';",

    """fun maiusculaOuMinuscula : Char -> String;
    let maiusculaOuMinuscula c =
      when c is
        'A', 'E', 'I', 'O', 'U' -> "vogal maiuscula";
        _                        -> "outra";
      end;
    maiusculaOuMinuscula('A'); maiusculaOuMinuscula('b');""",

    # --- F. Extensão: Funções recursivas ---
    """fun fat : Int -> Int;
    let fat n = if n <= 0 then 1 else n * fat(n - 1);
    fat(0); fat(1); fat(5);""",

    """fun fib : Int -> Int;
    let fib n = if n <= 0 then 0
                else if n == 1 then 1
                else fib(n - 1) + fib(n - 2);
    fib(7); fib(10);""",

    """fun somaAte : Int -> Int;
    let somaAte n = if n <= 0 then 0 else n + somaAte(n - 1);
    somaAte(10);""",
]

for frase in exemplos:
    print("----------------------")
    print(f"--- frase: {frase!r}")
    res = ag.parse(frase)
    print("AST:")
    pp.pprint(res)
    print()
