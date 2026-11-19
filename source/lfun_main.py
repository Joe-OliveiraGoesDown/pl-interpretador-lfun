"""
lfun_main.py  —  Programa principal do interpretador LFun
Processamento de Linguagens · ESI · IPCA · 2025/2026

Uso:
    python lfun_main.py entrada.lf          # interpreta um ficheiro
    python lfun_main.py --ast entrada.lf    # mostra também a AST
    python lfun_main.py                     # modo interativo (stdin)
"""

import sys
from pprint import PrettyPrinter
from lfun_grammar import LFunGrammar
from lfun_eval    import LFunEval

pp = PrettyPrinter(sort_dicts=False, indent=2)

# Construir o analisador (lexer + parser)
lg = LFunGrammar()
lg.build()


def mostrar_erro(e):
    """Mostra uma mensagem de erro sem repetir o prefixo 'Erro'."""
    msg = str(e)
    print(msg if msg.startswith("Erro") else f"Erro: {msg}", file=sys.stderr)


def executar(fonte, mostrar_ast=False):
    """Analisa e executa um programa. Devolve True se não houve erros."""
    # Um programa só com comentários (ou vazio) não tem instruções a executar
    lg.lexer.erros = 0
    lg.lexer.input(fonte)
    if lg.lexer.lexer.token() is None and lg.lexer.erros == 0:
        return True
    ast = lg.parse(fonte)
    if lg.erros:
        print(f"{lg.erros} erro(s) léxico(s)/sintático(s): o programa não foi executado.",
              file=sys.stderr)
        return False
    if ast is None:
        return True                     # programa vazio (só comentários)
    if mostrar_ast:
        pp.pprint(ast)
    try:
        LFunEval.evaluate(ast)
        return True
    except Exception as e:
        mostrar_erro(e)
        return False


args = [a for a in sys.argv[1:] if a != '--ast']
ver_ast = '--ast' in sys.argv[1:]

# ──────────────────────────────────────────────────────────────────────
# Modo ficheiro
# ──────────────────────────────────────────────────────────────────────
if args:
    try:
        with open(args[0], 'r', encoding='utf-8') as f:
            fonte = f.read()
    except OSError as e:
        print(f"Erro: não foi possível abrir '{args[0]}': {e.strerror}", file=sys.stderr)
        sys.exit(2)
    sys.exit(0 if executar(fonte, ver_ast) else 1)

# ──────────────────────────────────────────────────────────────────────
# Modo interativo: cada instrução é executada quando termina em ';'
# (as definições anteriores mantêm-se). Linha vazia ou Ctrl+D para sair.
# ──────────────────────────────────────────────────────────────────────
print("LFun — modo interativo  (linha vazia ou Ctrl+D para sair)")
buffer = ""
while True:
    try:
        linha = input(">> " if not buffer else ".. ")
    except (EOFError, KeyboardInterrupt):
        print()
        break
    if linha.strip() == "" and not buffer:
        break
    buffer += linha + "\n"
    if buffer.strip().endswith(';'):
        executar(buffer, ver_ast)
        buffer = ""
