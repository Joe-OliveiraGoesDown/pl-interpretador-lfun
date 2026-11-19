# lfun_lexer_test.py  —  Testes do analisador léxico da linguagem LFun
# Estrutura idêntica ao arith_lexer_test.py das aulas
from lfun_lexer import LFunLexer

exemplos = [
    # --- A. Expressões aritméticas e booleanas ---
    "3 + 4;",
    "10 - 2 * 3;",
    "(8 + 2) * 5;",
    "3 < 5;",
    "10 == 7;",
    "not true;",

    # --- B. Definições com let ---
    "let base : Int = 10;",
    "let ativo : Bool = true;",
    "let area : Int = largura * altura;",

    # --- C. Funções ---
    "fun inc : Int -> Int;",
    "let inc x = x + 1;",
    "inc(5);",

    # --- D. Condicional e seleção de casos ---
    "if n < 0 then 0 - n else n;",
    """when (n) is
        0 -> true;
        _ -> false;
    end;""",

    # --- E. Comentários ---
    "3 + 4; -- isto é um comentário",
    "{- comentário\n   multi-linha -} 5;",

    # --- F. Extensão: Char e String ---
    "let c : Char = 'A';",
    'let s : String = "ola mundo";',
    '"hello" ++ " world";',
    "'a' ++ 'b';",
    "fun maiuscula : Char -> String;",

    # --- F. Extensão: Funções recursivas ---
    "fun fat : Int -> Int;",
    "let fat n = if n <= 0 then 1 else n * fat(n - 1);",
    "fat(5);",
]

for frase in exemplos:
    print("----------------------")
    print(f"frase: {frase!r}")
    al = LFunLexer()
    al.build()
    al.input(frase)
    print("tokens: ", end="")
    while True:
        tk = al.token()
        if not tk:
            break
        print(tk, end=" ")
    print()
