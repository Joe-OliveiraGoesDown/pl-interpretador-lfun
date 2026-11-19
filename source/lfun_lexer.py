"""
lfun_lexer.py  —  Analisador Léxico da linguagem LFun
Processamento de Linguagens · ESI · IPCA · 2025/2026

Estrutura idêntica ao ArithLexer das aulas:
  - classe LFunLexer
  - tokens compostos (multi-char) → funções t_xxx
  - tokens simples (1 char)       → literals
  - palavras reservadas           → dicionário checked em t_varid
"""
import sys

import ply.lex as plex


class LFunLexer:

    # ------------------------------------------------------------------
    # Palavras reservadas: quando o lexer lê um varid, verifica aqui
    # se é palavra reservada e muda o tipo do token.
    # ------------------------------------------------------------------
    reserved = {
        'let'   : 'LET',
        'fun'   : 'FUN',
        'if'    : 'IF',
        'then'  : 'THEN',
        'else'  : 'ELSE',
        'when'  : 'WHEN',
        'is'    : 'IS',
        'end'   : 'END',
        'true'  : 'TRUE',
        'false' : 'FALSE',
        'Int'   : 'TINT',
        'Bool'  : 'TBOOL',
        'Char'  : 'TCHAR',    # Extensão: tipo caractere
        'String': 'TSTRING',  # Extensão: tipo string
        'not'   : 'NOT',
    }

    # ------------------------------------------------------------------
    # Lista de tokens (nomes) — inclui os nomes das palavras reservadas
    # ------------------------------------------------------------------
    tokens = [
        'num',          # literal inteiro: 42
        'varid',        # identificador:   x, area, base2
        'ARROW',        # ->
        'EQ',           # ==
        'LE',           # <=
        'GE',           # >=
        'NEQ',          # !=
        'AND',          # &&
        'OR',           # ||
        'CONCAT',       # Extensão: ++  (concatenação de Char/String)
        'charlit',      # Extensão: literal de caractere, ex: 'a'
        'strlit',       # Extensão: literal de string,    ex: "ola"
    ] + list(reserved.values())   # LET, FUN, IF, ..., TCHAR, TSTRING

    # ------------------------------------------------------------------
    # Literais: caracteres simples usados diretamente nas regras
    # ------------------------------------------------------------------
    literals = [
        '+', '-', '*', '/', '%',   # aritméticos
        '<', '>',                   # relacionais simples
        '(', ')',                   # parênteses
        ':', ';', '=', ',',         # pontuação
        '_',                        # wildcard nos padrões
    ]

    # Ignora espaços e tabs (mas NÃO \n — tratado por t_newline para contar linhas)
    t_ignore = ' \t\r'

    # ------------------------------------------------------------------
    # Regras de tokens — FUNÇÕES têm prioridade sobre literais.
    # Os tokens de 2 chars (ARROW, EQ, …) devem vir ANTES dos
    # de 1 char para que '->' seja reconhecido antes de '-'.
    # ------------------------------------------------------------------

    def t_ARROW(self, t):
        r'->'
        return t

    def t_EQ(self, t):
        r'=='
        return t

    def t_LE(self, t):
        r'<='
        return t

    def t_GE(self, t):
        r'>='
        return t

    def t_NEQ(self, t):
        r'!='
        return t

    def t_AND(self, t):
        r'&&'
        return t

    def t_OR(self, t):
        r'\|\|'
        return t

    # ------------------------------------------------------------------
    # Extensão: operador de concatenação ++ (deve vir antes do literal '+')
    # ------------------------------------------------------------------

    def t_CONCAT(self, t):
        r'\+\+'
        return t

    # ------------------------------------------------------------------
    # Extensão: literal de caractere  'x'  (um único char entre aspas simples)
    # ------------------------------------------------------------------

    def t_charlit(self, t):
        r"'[^'\\]'"
        t.value = t.value[1]   # extrai o caractere entre as aspas
        return t

    # ------------------------------------------------------------------
    # Extensão: literal de string  "..."  (sequência entre aspas duplas)
    # -----------------------------------------------------------------

    def t_strlit(self, t):
        r'"[^"\\]*"'
        t.value = t.value[1:-1]   # remove as aspas delimitadoras
        return t

    def t_num(self, t):
        r'[0-9]+'
        t.value = int(t.value)
        return t

    def t_varid(self, t):
        r'[a-zA-Z][a-zA-Z0-9_]*'
        # Verificar se é palavra reservada; se não, fica como 'varid'
        t.type = LFunLexer.reserved.get(t.value, 'varid')
        return t

    # ------------------------------------------------------------------
    # Comentários — não devolvem token (são ignorados)
    # ------------------------------------------------------------------

    def t_comentario_multi(self, t):
        r'\{-(.|\n)*?-\}'
        # Comentário de várias linhas: {- ... -}
        t.lexer.lineno += t.value.count('\n')

    def t_comentario_linha(self, t):
        r'--[^\n]*'
        # Comentário de linha única: -- ...
        pass

    # ------------------------------------------------------------------
    # Controlo de linhas e erros
    # ------------------------------------------------------------------

    def t_newline(self, t):
        r'\n+'
        t.lexer.lineno += len(t.value)

    def t_error(self, t):
        self.erros = getattr(self, 'erros', 0) + 1
        print(f"Erro léxico: caractere inválido '{t.value[0]}' na linha {t.lexer.lineno}", file=sys.stderr)
        t.lexer.skip(1)

    # ------------------------------------------------------------------
    # Métodos obrigatórios (mesma interface do ArithLexer das aulas)
    # ------------------------------------------------------------------

    def __init__(self):
        self.lexer = None

    def build(self, **kwargs):
        """Inicializa o analisador léxico."""
        self.lexer = plex.lex(module=self, **kwargs)

    def input(self, string):
        """Define o texto de entrada."""
        self.lexer.input(string)

    def token(self):
        """Devolve o próximo token (tipo apenas, como no ArithLexer)."""
        tok = self.lexer.token()
        return tok if tok is None else tok.type
