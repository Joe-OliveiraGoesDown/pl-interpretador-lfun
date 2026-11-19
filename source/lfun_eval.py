"""
lfun_eval.py  —  Avaliador / Análise Semântica da linguagem LFun
Processamento de Linguagens · ESI · IPCA · 2025/2026

Estrutura idêntica ao ArithEval das aulas:
  - classe LFunEval
  - tabela de símbolos (symbols) para variáveis
  - dicionários separados para assinaturas e definições de funções
  - evaluate() percorre a AST recursivamente e verifica tipos

Tipos suportados: 'Int', 'Bool', 'Char', 'String'

Nós da AST (dicionários):
  {'op': 'seq',      'args': [stmt, ...]}
  {'op': 'expr_stmt','args': [expr]}
  {'op': 'let_val',  'args': [nome, tipo_decl, expr]}
  {'op': 'let_fun',  'args': [nome_f, param, expr_corpo]}
  {'op': 'fun_decl', 'args': [nome_f, tipo_param, tipo_ret]}
  {'op': '+'/'-'/…,  'args': [esq, dir]}
  {'op': '++',       'args': [esq, dir]}   ← concatenação Char/String
  {'op': 'uminus',   'args': [expr]}
  {'op': 'not',      'args': [expr]}
  {'op': 'if',       'args': [cond, then_e, else_e]}
  {'op': 'when',     'args': [subj, [(pats, res), ...]]}
  {'op': 'call',     'args': [nome_f, arg_expr]}
  {'var': nome}       — referência a variável
  {'char': c}         — literal de caractere (Extensão)
  {'str':  s}         — literal de string    (Extensão)
  int / bool          — literais
"""


class LFunEval:

    # ------------------------------------------------------------------
    # Tabela de símbolos e de funções (estado global do interpretador)
    # ------------------------------------------------------------------
    symbols  = {}   # nome  → {'type': T,  'value': V}
    fun_sigs = {}   # nome  → {'param_type': T1, 'ret_type': T2}
    fun_defs = {}   # nome  → {'param': P, 'body': AST}

    # ------------------------------------------------------------------
    # Operadores aritméticos simples (Int × Int → Int)
    # ------------------------------------------------------------------
    _arith = {
        '+': lambda a, b: a + b,
        '-': lambda a, b: a - b,
        '*': lambda a, b: a * b,
        '/': lambda a, b: a // b,
        '%': lambda a, b: a % b,
    }

    # ------------------------------------------------------------------
    # Operadores relacionais (Int × Int → Bool)
    # ------------------------------------------------------------------
    _relac = {
        '<' : lambda a, b: a <  b,
        '>' : lambda a, b: a >  b,
        '<=': lambda a, b: a <= b,
        '>=': lambda a, b: a >= b,
    }

    # ==================================================================
    # ANÁLISE SEMÂNTICA ESTÁTICA (inferência de tipos sem avaliar)
    # ==================================================================
    # Permite detetar erros de tipos em código que não chega a ser
    # executado: ramos do if que não são escolhidos, casos do when e
    # corpos de funções (verificados na definição e não só na chamada).

    @staticmethod
    def inferir(ast, ambiente=None):
        """Devolve o tipo de uma expressão. 'ambiente' liga nomes locais
        (parâmetros de funções) aos seus tipos."""
        amb = ambiente or {}

        if type(ast) is bool: return 'Bool'
        if type(ast) is int:  return 'Int'
        if type(ast) is not dict:
            raise Exception(f"Nó da AST inválido: {ast!r}")
        if 'char' in ast: return 'Char'
        if 'str'  in ast: return 'String'

        if 'var' in ast:
            nome = ast['var']
            if nome in amb:                 return amb[nome]
            if nome in LFunEval.symbols:    return LFunEval.symbols[nome]['type']
            raise Exception(f"Variável '{nome}' não definida")

        op, args = ast['op'], ast['args']
        t = lambda e: LFunEval.inferir(e, amb)

        if op in LFunEval._arith or op in LFunEval._relac:
            l, r = t(args[0]), t(args[1])
            if l != 'Int' or r != 'Int':
                raise Exception(f"Erro de tipos: '{op}' requer Int e Int, recebeu {l} e {r}")
            return 'Int' if op in LFunEval._arith else 'Bool'

        if op in ('==', '!='):
            l, r = t(args[0]), t(args[1])
            if l != r:
                raise Exception(f"Erro de tipos: '{op}' requer operandos do mesmo tipo, recebeu {l} e {r}")
            return 'Bool'

        if op in ('&&', '||'):
            l, r = t(args[0]), t(args[1])
            if l != 'Bool' or r != 'Bool':
                raise Exception(f"Erro de tipos: '{op}' requer Bool e Bool, recebeu {l} e {r}")
            return 'Bool'

        if op == 'not':
            a = t(args[0])
            if a != 'Bool':
                raise Exception(f"Erro de tipos: 'not' requer Bool, recebeu {a}")
            return 'Bool'

        if op == 'uminus':
            a = t(args[0])
            if a != 'Int':
                raise Exception(f"Erro de tipos: '-' unário requer Int, recebeu {a}")
            return 'Int'

        if op == '++':
            l, r = t(args[0]), t(args[1])
            if l not in ('Char', 'String') or r not in ('Char', 'String'):
                raise Exception(f"Erro de tipos: '++' requer Char ou String em ambos os lados, recebeu {l} e {r}")
            return 'String'

        if op == 'if':
            c = t(args[0])
            if c != 'Bool':
                raise Exception(f"Erro de tipos: condição do 'if' deve ser Bool, recebeu {c}")
            t1, t2 = t(args[1]), t(args[2])
            if t1 != t2:
                raise Exception(f"Erro de tipos: os ramos do 'if' têm tipos diferentes ({t1} e {t2})")
            return t1

        if op == 'when':
            ts = t(args[0])
            tipo_res = None
            for padroes, expr_res in args[1]:
                for pat in padroes:
                    tp = LFunEval._tipo_padrao(pat)
                    if tp is not None and tp != ts:
                        raise Exception(f"Erro de tipos: padrão {LFunEval._fmt(pat, tp)} ({tp}) incompatível com {ts} no 'when'")
                tr = t(expr_res)
                if tipo_res is None:
                    tipo_res = tr
                elif tr != tipo_res:
                    raise Exception(f"Erro de tipos: os casos do 'when' têm tipos diferentes ({tipo_res} e {tr})")
            return tipo_res

        if op == 'call':
            nome_f = args[0]
            if nome_f not in LFunEval.fun_sigs:
                raise Exception(f"Função '{nome_f}' não declarada com 'fun'")
            sig = LFunEval.fun_sigs[nome_f]
            ta = t(args[1])
            if ta != sig['param_type']:
                raise Exception(f"Erro de tipos: '{nome_f}' espera {sig['param_type']}, recebeu {ta}")
            return sig['ret_type']

        raise Exception(f"Operador desconhecido na AST: '{op}'")

    @staticmethod
    def _tipo_padrao(pat):
        """Tipo de um padrão do when ('_' é compatível com qualquer tipo)."""
        if pat == '_':               return None
        if isinstance(pat, bool):    return 'Bool'
        if isinstance(pat, int):     return 'Int'
        if isinstance(pat, str):     return 'Char'
        return None

    # ==================================================================
    # PONTO DE ENTRADA
    # ==================================================================

    @staticmethod
    def evaluate(ast):
        """
        Avalia um nó da AST e devolve (valor, tipo).
        Tipos possíveis: 'Int', 'Bool', 'Char', 'String', None (instruções).
        """
        # Literal inteiro
        if type(ast) is int:
            return ast, 'Int'

        # Literal booleano  (bool é subclasse de int — testar ANTES de int)
        if type(ast) is bool:
            return ast, 'Bool'

        # Nó dicionário → despacho
        if type(ast) is dict:
            # Extensão: literal de caractere  {'char': 'x'}
            if 'char' in ast:
                return ast['char'], 'Char'
            # Extensão: literal de string  {'str': "hello"}
            if 'str' in ast:
                return ast['str'], 'String'
            return LFunEval._eval_node(ast)

        raise Exception(f"Nó da AST desconhecido: {ast!r}")

    # ==================================================================
    # DESPACHO PRINCIPAL
    # ==================================================================

    @staticmethod
    def _eval_node(ast):

        # ── referência a variável ──────────────────────────────────────
        if 'var' in ast:
            nome = ast['var']
            if nome not in LFunEval.symbols:
                raise Exception(f"Variável '{nome}' não definida")
            entry = LFunEval.symbols[nome]
            return entry['value'], entry['type']

        op = ast['op']

        # ── sequência de instruções ────────────────────────────────────
        if op == 'seq':
            resultado = (None, None)
            for stmt in ast['args']:
                resultado = LFunEval.evaluate(stmt)
            return resultado

        # ── instrução-expressão: imprime resultado ─────────────────────
        if op == 'expr_stmt':
            LFunEval.inferir(ast['args'][0])
            val, typ = LFunEval.evaluate(ast['args'][0])
            if val is not None:
                print(f"resultado: {LFunEval._fmt(val, typ)} tipo: {typ}")
            return val, typ

        # ── definição de variável: let x : T = expr ───────────────────
        if op == 'let_val':
            nome, tipo_decl, expr = ast['args']
            if nome in LFunEval.symbols or nome in LFunEval.fun_sigs:
                raise Exception(
                    f"'{nome}' já foi definido: as definições com let são únicas "
                    f"e não podem ser alteradas"
                )
            tipo_inf = LFunEval.inferir(expr)
            if tipo_inf != tipo_decl:
                raise Exception(
                    f"Erro de tipos em '{nome}': declarado {tipo_decl} "
                    f"mas a expressão tem tipo {tipo_inf}"
                )
            val, tipo_inf = LFunEval.evaluate(expr)
            if tipo_inf != tipo_decl:
                raise Exception(
                    f"Erro de tipos em '{nome}': declarado {tipo_decl} "
                    f"mas a expressão tem tipo {tipo_inf}"
                )
            LFunEval.symbols[nome] = {'type': tipo_decl, 'value': val}
            return None, None

        # ── assinatura de função: fun f : T1 -> T2 ────────────────────
        if op == 'fun_decl':
            nome, tipo_param, tipo_ret = ast['args']
            if nome in LFunEval.fun_sigs or nome in LFunEval.symbols:
                raise Exception(f"'{nome}' já foi declarado")
            LFunEval.fun_sigs[nome] = {'param_type': tipo_param, 'ret_type': tipo_ret}
            return None, None

        # ── definição de função: let f param = expr ───────────────────
        if op == 'let_fun':
            nome, param, corpo = ast['args']
            if nome not in LFunEval.fun_sigs:
                raise Exception(
                    f"Função '{nome}' não tem assinatura 'fun' declarada antes"
                )
            if nome in LFunEval.fun_defs:
                raise Exception(f"A função '{nome}' já tem definição")
            sig = LFunEval.fun_sigs[nome]
            tipo_corpo = LFunEval.inferir(corpo, {param: sig['param_type']})
            if tipo_corpo != sig['ret_type']:
                raise Exception(
                    f"Erro de tipos: '{nome}' foi declarada a devolver "
                    f"{sig['ret_type']}, mas o corpo tem tipo {tipo_corpo}"
                )
            LFunEval.fun_defs[nome] = {'param': param, 'body': corpo}
            return None, None

        # ── operadores aritméticos: Int × Int → Int ───────────────────
        if op in LFunEval._arith:
            lval, ltype = LFunEval.evaluate(ast['args'][0])
            rval, rtype = LFunEval.evaluate(ast['args'][1])
            if ltype != 'Int' or rtype != 'Int':
                raise Exception(
                    f"Erro de tipos: '{op}' requer Int e Int, "
                    f"recebeu {ltype} e {rtype}"
                )
            if op == '/' and rval == 0:
                raise Exception("Erro: divisão por zero")
            if op == '%' and rval == 0:
                raise Exception("Erro: módulo por zero")
            return LFunEval._arith[op](lval, rval), 'Int'

        # ── operadores relacionais: Int × Int → Bool ──────────────────
        if op in LFunEval._relac:
            lval, ltype = LFunEval.evaluate(ast['args'][0])
            rval, rtype = LFunEval.evaluate(ast['args'][1])
            if ltype != 'Int' or rtype != 'Int':
                raise Exception(
                    f"Erro de tipos: '{op}' requer Int e Int, "
                    f"recebeu {ltype} e {rtype}"
                )
            return LFunEval._relac[op](lval, rval), 'Bool'

        # ── igualdade: T × T → Bool ───────────────────────────────────
        if op in ('==', '!='):
            lval, ltype = LFunEval.evaluate(ast['args'][0])
            rval, rtype = LFunEval.evaluate(ast['args'][1])
            if ltype != rtype:
                raise Exception(
                    f"Erro de tipos: '{op}' requer operandos do mesmo tipo, "
                    f"recebeu {ltype} e {rtype}"
                )
            resultado = (lval == rval) if op == '==' else (lval != rval)
            return resultado, 'Bool'

        # ── lógicos: Bool × Bool → Bool ───────────────────────────────
        if op == '&&':
            lval, ltype = LFunEval.evaluate(ast['args'][0])
            rval, rtype = LFunEval.evaluate(ast['args'][1])
            if ltype != 'Bool' or rtype != 'Bool':
                raise Exception(
                    f"Erro de tipos: '&&' requer Bool e Bool, "
                    f"recebeu {ltype} e {rtype}"
                )
            return lval and rval, 'Bool'

        if op == '||':
            lval, ltype = LFunEval.evaluate(ast['args'][0])
            rval, rtype = LFunEval.evaluate(ast['args'][1])
            if ltype != 'Bool' or rtype != 'Bool':
                raise Exception(
                    f"Erro de tipos: '||' requer Bool e Bool, "
                    f"recebeu {ltype} e {rtype}"
                )
            return lval or rval, 'Bool'

        # ── unário not ────────────────────────────────────────────────
        if op == 'not':
            val, typ = LFunEval.evaluate(ast['args'][0])
            if typ != 'Bool':
                raise Exception(
                    f"Erro de tipos: 'not' requer Bool, recebeu {typ}"
                )
            return not val, 'Bool'

        # ── menos unário ──────────────────────────────────────────────
        if op == 'uminus':
            val, typ = LFunEval.evaluate(ast['args'][0])
            if typ != 'Int':
                raise Exception(
                    f"Erro de tipos: '-' unário requer Int, recebeu {typ}"
                )
            return -val, 'Int'

        # ── condicional if-then-else ───────────────────────────────────
        # NOTA: avaliação LAZY — apenas o ramo selecionado é avaliado.
        # Avaliar ambos os ramos causaria recursão infinita em funções
        # recursivas (ex: fat(n) = if n<=0 then 1 else n*fat(n-1)).
        if op == 'if':
            cval, ctype = LFunEval.evaluate(ast['args'][0])
            if ctype != 'Bool':
                raise Exception(
                    f"Erro de tipos: condição do 'if' deve ser Bool, "
                    f"recebeu {ctype}"
                )
            if cval:
                return LFunEval.evaluate(ast['args'][1])
            else:
                return LFunEval.evaluate(ast['args'][2])

        # ── seleção de padrões: when expr is cases end ─────────────────
        if op == 'when':
            sval, stype = LFunEval.evaluate(ast['args'][0])
            cases = ast['args'][1]   # lista de (padrões, expr_resultado)
            for padroes, expr_res in cases:
                for pat in padroes:
                    if LFunEval._match(pat, sval, stype):
                        return LFunEval.evaluate(expr_res)
            raise Exception("Nenhum padrão correspondeu na expressão 'when'")

        # ── Extensão: concatenação Char/String  expr ++ expr ──────────────
        if op == '++':
            lval, ltype = LFunEval.evaluate(ast['args'][0])
            rval, rtype = LFunEval.evaluate(ast['args'][1])
            tipos_validos = {'Char', 'String'}
            if ltype not in tipos_validos or rtype not in tipos_validos:
                raise Exception(
                    f"Erro de tipos: '++' requer Char ou String em ambos os lados, "
                    f"recebeu {ltype} e {rtype}"
                )
            return lval + rval, 'String'

        # ── chamada de função: f(arg) ──────────────────────────────────
        if op == 'call':
            nome_f = ast['args'][0]
            aval, atype = LFunEval.evaluate(ast['args'][1])

            if nome_f not in LFunEval.fun_sigs:
                raise Exception(f"Função '{nome_f}' não declarada com 'fun'")

            sig = LFunEval.fun_sigs[nome_f]
            if atype != sig['param_type']:
                raise Exception(
                    f"Erro de tipos: '{nome_f}' espera {sig['param_type']}, "
                    f"recebeu {atype}"
                )
            if nome_f not in LFunEval.fun_defs:
                raise Exception(
                    f"Função '{nome_f}' não tem definição ('let')"
                )

            defn = LFunEval.fun_defs[nome_f]

            # Guardar ambiente, ligar parâmetro, avaliar corpo, restaurar
            saved = dict(LFunEval.symbols)
            LFunEval.symbols[defn['param']] = {
                'type': sig['param_type'], 'value': aval
            }
            rval, rtype = LFunEval.evaluate(defn['body'])
            LFunEval.symbols = saved

            if rtype != sig['ret_type']:
                raise Exception(
                    f"Erro de tipos: '{nome_f}' devia retornar "
                    f"{sig['ret_type']}, retornou {rtype}"
                )
            return rval, rtype

        raise Exception(f"Operador desconhecido na AST: '{op}'")

    # ==================================================================
    # UTILITÁRIOS
    # ==================================================================

    @staticmethod
    def _match(padrao, val, tipo):
        """Verifica se um valor corresponde a um padrão."""
        if padrao == '_':            return True           # wildcard
        if padrao is True:           return tipo == 'Bool' and val is True
        if padrao is False:          return tipo == 'Bool' and val is False
        if isinstance(padrao, int):  return tipo == 'Int'  and val == padrao
        # Extensão: padrão de caractere  'x'
        if isinstance(padrao, str) and len(padrao) == 1:
            return tipo == 'Char' and val == padrao
        return False

    @staticmethod
    def _fmt(val, tipo):
        """Formata um valor para apresentação."""
        if tipo == 'Bool':   return 'true' if val else 'false'
        if tipo == 'Char':   return f"'{val}'"        # Extensão: mostra 'x'
        if tipo == 'String': return f'"{val}"'        # Extensão: mostra "..."
        return str(val)
