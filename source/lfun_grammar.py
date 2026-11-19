"""
lfun_grammar.py  —  Analisador Sintático da linguagem LFun
Processamento de Linguagens · ESI · IPCA · 2025/2026

Estrutura idêntica ao ArithGrammar das aulas:
  - classe LFunGrammar
  - regras de produção como métodos p_xxx
  - AST representada como dicionários Python  {'op': ..., 'args': [...]}
  - precedência de operadores resolve conflitos shift/reduce

Gramática (notação BNF, como nas aulas 15 e 16):

  Program  → StmtList

  StmtList → StmtList Stmt
           | Stmt

  Stmt     → Expr ';'
           | 'let' varid ':' Tipo '=' Expr ';'       (def. variável)
           | 'let' varid varid '=' Expr ';'           (def. função)
           | 'fun' varid ':' Tipo '->' Tipo ';'       (assinatura)

  Tipo     → 'Int' | 'Bool'

  Expr     → Expr '+' Expr  | Expr '-' Expr  | Expr '*' Expr
           | Expr '/' Expr  | Expr '%' Expr
           | Expr '<' Expr  | Expr '>' Expr
           | Expr LE Expr   | Expr GE Expr
           | Expr EQ Expr   | Expr NEQ Expr
           | Expr AND Expr  | Expr OR Expr
           | NOT Expr
           | '-' Expr                                  (menos unário)
           | 'if' Expr 'then' Expr 'else' Expr
           | 'when' Expr 'is' CaseList 'end'
           | varid '(' Expr ')'                        (chamada)
           | '(' Expr ')'
           | num | 'true' | 'false' | varid

  CaseList → CaseList Case | Case
  Case     → PatList '->' Expr ';'
  PatList  → PatList ',' Pat | Pat
  Pat      → num | '-' num | 'true' | 'false' | '_'
"""
import sys

import ply.yacc as pyacc
from lfun_lexer import LFunLexer


class LFunGrammar:

    # ------------------------------------------------------------------
    # Tabela de precedência (resolve conflitos shift/reduce — aula 18)
    # Entradas mais abaixo → MAIOR precedência
    # ------------------------------------------------------------------
    precedence = (
        ('right', 'ELSE'),                           # if-then-else
        ('left',  'OR'),                             # ||
        ('left',  'AND'),                            # &&
        ('right', 'NOT'),                            # not
        ('nonassoc', '<', '>', 'LE', 'GE', 'EQ', 'NEQ'),  # relacionais
        ('left',  '+', '-', 'CONCAT'),               # adição/subtração/concatenação
        ('left',  '*', '/', '%'),                    # mult/div/mod
        ('right', 'UMINUS'),                         # -expr (unário)
    )

    # ------------------------------------------------------------------
    # Inicialização
    # ------------------------------------------------------------------

    def __init__(self):
        self.yacc   = None
        self.lexer  = None
        self.tokens = None

    def build(self, **kwargs):
        """Inicializa o lexer e o parser."""
        self.lexer  = LFunLexer()
        self.lexer.build(**kwargs)
        self.tokens = self.lexer.tokens          # PLY precisa disto
        self.yacc   = pyacc.yacc(module=self, **kwargs)

    def parse(self, string):
        """Analisa uma string e devolve a AST. Os erros ficam em self.erros."""
        self.erros = 0
        self.lexer.erros = 0
        self.lexer.input(string)
        self.lexer.lexer.lineno = 1
        ast = self.yacc.parse(lexer=self.lexer.lexer)
        self.erros += self.lexer.erros       # erros léxicos + sintáticos
        return ast

    # ==================================================================
    # REGRAS DE PRODUÇÃO  (p[0] = nó AST; p[1], p[2], … = filhos)
    # ==================================================================

    # ------------------------------------------------------------------
    # Programa: sequência de instruções
    # ------------------------------------------------------------------

    def p_program(self, p):
        """ Program : StmtList """
        p[0] = p[1]

    def p_stmtlist_seq(self, p):
        """ StmtList : StmtList Stmt """
        p[1]['args'].append(p[2])
        p[0] = p[1]

    def p_stmtlist_single(self, p):
        """ StmtList : Stmt """
        p[0] = {'op': 'seq', 'args': [p[1]]}

    # ------------------------------------------------------------------
    # Instruções
    # ------------------------------------------------------------------

    def p_stmt_expr(self, p):
        """ Stmt : Expr ';' """
        # Expressão avulsa — o evaluador irá imprimir o resultado
        p[0] = {'op': 'expr_stmt', 'args': [p[1]]}

    def p_stmt_wh_val(self, p):
        """ Stmt : LET varid ':' Tipo '=' Expr ';' """
        # let nome : Tipo = expr ;
        p[0] = {'op': 'let_val', 'args': [p[2], p[4], p[6]]}

    def p_stmt_let_fun(self, p):
        """ Stmt : LET varid varid '=' Expr ';' """
        # let nome_funcao param = expr ;
        p[0] = {'op': 'let_fun', 'args': [p[2], p[3], p[5]]}

    def p_stmt_fun_decl(self, p):
        """ Stmt : FUN varid ':' Tipo ARROW Tipo ';' """
        # fun nome : TipoParam -> TipoRet ;
        p[0] = {'op': 'fun_decl', 'args': [p[2], p[4], p[6]]}

    # ------------------------------------------------------------------
    # Tipos
    # ------------------------------------------------------------------

    def p_tipo_int(self, p):
        """ Tipo : TINT """
        p[0] = 'Int'

    def p_tipo_bool(self, p):
        """ Tipo : TBOOL """
        p[0] = 'Bool'

    def p_tipo_char(self, p):
        """ Tipo : TCHAR """
        p[0] = 'Char'

    def p_tipo_string(self, p):
        """ Tipo : TSTRING """
        p[0] = 'String'

    # ------------------------------------------------------------------
    # Expressões — operadores binários
    # ------------------------------------------------------------------

    def p_expr_binop(self, p):
        """ Expr : Expr '+' Expr
                 | Expr '-' Expr
                 | Expr '*' Expr
                 | Expr '/' Expr
                 | Expr '%' Expr
                 | Expr '<' Expr
                 | Expr '>' Expr
                 | Expr LE  Expr
                 | Expr GE  Expr
                 | Expr EQ  Expr
                 | Expr NEQ Expr
                 | Expr AND Expr
                 | Expr OR  Expr """
        #        0    1   2   3
        p[0] = {'op': p[2], 'args': [p[1], p[3]]}

    # ------------------------------------------------------------------
    # Expressões — operadores unários
    # ------------------------------------------------------------------

    def p_expr_uminus(self, p):
        """ Expr : '-' Expr %prec UMINUS """
        p[0] = {'op': 'uminus', 'args': [p[2]]}

    def p_expr_not(self, p):
        """ Expr : NOT Expr """
        p[0] = {'op': 'not', 'args': [p[2]]}

    # ------------------------------------------------------------------
    # Expressões — condicional if-then-else
    # ------------------------------------------------------------------

    def p_expr_if(self, p):
        """ Expr : IF Expr THEN Expr ELSE Expr """
        #          1   2    3    4    5    6
        p[0] = {'op': 'if', 'args': [p[2], p[4], p[6]]}

    # ------------------------------------------------------------------
    # Expressões — when … is … end  (seleção de padrões)
    # ------------------------------------------------------------------

    def p_expr_when(self, p):
        """ Expr : WHEN Expr IS CaseList END """
        #          1    2    3  4        5
        p[0] = {'op': 'when', 'args': [p[2], p[4]]}

    # ------------------------------------------------------------------
    # Lista de casos do when
    # ------------------------------------------------------------------

    def p_caselist_multi(self, p):
        """ CaseList : CaseList Case """
        p[0] = p[1] + [p[2]]

    def p_caselist_single(self, p):
        """ CaseList : Case """
        p[0] = [p[1]]

    def p_case(self, p):
        """ Case : PatList ARROW Expr ';' """
        # (lista_padrões, expr_resultado)
        p[0] = (p[1], p[3])

    # ------------------------------------------------------------------
    # Lista de padrões (permite -1, 1 -> true)
    # ------------------------------------------------------------------

    def p_patlist_multi(self, p):
        """ PatList : PatList ',' Pat """
        p[0] = p[1] + [p[3]]

    def p_patlist_single(self, p):
        """ PatList : Pat """
        p[0] = [p[1]]

    def p_pat_num(self, p):
        """ Pat : num """
        p[0] = p[1]           # inteiro positivo

    def p_pat_neg(self, p):
        """ Pat : '-' num """
        p[0] = -p[2]          # inteiro negativo

    def p_pat_true(self, p):
        """ Pat : TRUE """
        p[0] = True

    def p_pat_false(self, p):
        """ Pat : FALSE """
        p[0] = False

    def p_pat_wild(self, p):
        """ Pat : '_' """
        p[0] = '_'            # wildcard (otherwise)

    def p_pat_char(self, p):
        """ Pat : charlit """
        p[0] = p[1]           # Extensão: padrão de caractere, ex: 'a'

    # ------------------------------------------------------------------
    # Expressões — chamada de função, parênteses, átomos
    # ------------------------------------------------------------------

    # ------------------------------------------------------------------
    # Extensão: concatenação  expr ++ expr  → Char/String
    # ------------------------------------------------------------------

    def p_expr_concat(self, p):
        """ Expr : Expr CONCAT Expr """
        p[0] = {'op': '++', 'args': [p[1], p[3]]}

    # ------------------------------------------------------------------
    # Extensão: literais de Char e String
    # ------------------------------------------------------------------

    def p_expr_charlit(self, p):
        """ Expr : charlit """
        p[0] = {'char': p[1]}

    def p_expr_strlit(self, p):
        """ Expr : strlit """
        p[0] = {'str': p[1]}

    def p_expr_call(self, p):
        """ Expr : varid '(' Expr ')' """
        p[0] = {'op': 'call', 'args': [p[1], p[3]]}

    def p_expr_paren(self, p):
        """ Expr : '(' Expr ')' """
        p[0] = p[2]

    def p_expr_num(self, p):
        """ Expr : num """
        p[0] = p[1]           # inteiro literal

    def p_expr_true(self, p):
        """ Expr : TRUE """
        p[0] = True

    def p_expr_false(self, p):
        """ Expr : FALSE """
        p[0] = False

    def p_expr_var(self, p):
        """ Expr : varid """
        p[0] = {'var': p[1]}

    # ------------------------------------------------------------------
    # Tratamento de erros sintáticos
    # ------------------------------------------------------------------

    def p_error(self, p):
        self.erros = getattr(self, 'erros', 0) + 1
        if p:
            print(f"Erro sintático: token inesperado '{p.value}' (tipo {p.type}) na linha {p.lineno}", file=sys.stderr)
        else:
            print("Erro sintático: fim de ficheiro inesperado", file=sys.stderr)
