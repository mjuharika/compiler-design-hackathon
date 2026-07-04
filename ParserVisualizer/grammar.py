import re

class Grammar:
    def __init__(self, raw_grammar_text):
        self.raw_text = raw_grammar_text
        self.rules = []          # List of tuples: (LHS String, RHS List of Strings)
        self.non_terminals = []  # List of unique non-terminals in order of appearance
        self.terminals = []      # List of unique terminals
        self.start_symbol = None
        self.parse_grammar()

    def parse_grammar(self):
        lines = self.raw_text.strip().split('\n')
        self.rules = []
        seen_lhs = set()
        lhs_order = []
        
        for line in lines:
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            
            # Split by ->, :=, =
            parts = re.split(r'->|:=|=', line, 1)
            if len(parts) != 2:
                continue
            
            lhs = parts[0].strip()
            if not lhs:
                continue
                
            if lhs not in seen_lhs:
                seen_lhs.add(lhs)
                lhs_order.append(lhs)
                
            rhs_options = parts[1].split('|')
            for option in rhs_options:
                option = option.strip()
                tokens = self.tokenize_rhs(option)
                self.rules.append((lhs, tokens))
        
        self.non_terminals = lhs_order
        if len(self.non_terminals) > 0:
            self.start_symbol = self.non_terminals[0]
            
        # Determine terminals
        all_rhs_tokens = set()
        for _, rhs in self.rules:
            for token in rhs:
                all_rhs_tokens.add(token)
                
        # Terminals are any tokens that are NOT non-terminals and are not epsilon "ε"
        non_terminals_set = set(self.non_terminals)
        terminals_set = all_rhs_tokens - non_terminals_set - {'ε'}
        self.terminals = sorted(list(terminals_set))

    def tokenize_rhs(self, rhs):
        rhs = rhs.strip()
        if not rhs:
            return ['ε']
            
        # Check if space-separated
        if ' ' in rhs:
            tokens = [t.strip() for t in rhs.split(' ') if t.strip()]
            cleaned = []
            for t in tokens:
                if t in ('epsilon', 'eps', 'λ', 'e', 'ε', '@'):
                    cleaned.append('ε')
                else:
                    cleaned.append(t)
            return cleaned
            
        # Character scan fallback with token groupings
        tokens = []
        i = 0
        n = len(rhs)
        while i < n:
            # Check for specific terminal patterns
            if rhs[i:i+2] == 'id':
                tokens.append('id')
                i += 2
            elif rhs[i:i+3] == 'num':
                tokens.append('num')
                i += 3
            elif rhs[i:i+7] == 'epsilon':
                tokens.append('ε')
                i += 7
            elif rhs[i:i+3] == 'eps':
                tokens.append('ε')
                i += 3
            elif rhs[i:i+5] == 'lambda':
                tokens.append('ε')
                i += 5
            elif rhs[i] in ('e', 'ε', 'λ', '@'):
                tokens.append('ε')
                i += 1
            else:
                tokens.append(rhs[i])
                i += 1
        return tokens

    def get_rules_for_lhs(self, lhs):
        return [rhs for l, rhs in self.rules if l == lhs]

    def to_dict(self):
        return {
            'rules': [{'lhs': lhs, 'rhs': rhs} for lhs, rhs in self.rules],
            'non_terminals': self.non_terminals,
            'terminals': self.terminals,
            'start_symbol': self.start_symbol
        }
