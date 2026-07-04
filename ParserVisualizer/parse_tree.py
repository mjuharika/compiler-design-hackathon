import json

class ParseTreeNode:
    def __init__(self, node_id, label, node_type='nonterminal', parent_id=None):
        self.id = node_id
        self.label = label
        self.type = node_type # 'root', 'nonterminal', 'terminal', 'epsilon', 'error'
        self.parent_id = parent_id
        self.step_created = 0
        self.step_processed = -1
        self.children = []

    def to_dict(self):
        return {
            'id': self.id,
            'label': self.label,
            'type': self.type,
            'parent_id': self.parent_id,
            'step_created': self.step_created,
            'step_processed': self.step_processed
        }

class ParseTree:
    def __init__(self, start_symbol):
        self.counter = 0
        self.root = ParseTreeNode(self.counter, start_symbol, 'root')
        self.nodes = {0: self.root}
        self.edges = []

    def create_children(self, parent_id, child_labels, step_idx, non_terminals):
        parent_node = self.nodes.get(parent_id)
        if not parent_node:
            return []

        child_ids = []
        for label in child_labels:
            self.counter += 1
            node_id = self.counter
            
            # Determine type
            if label == 'ε':
                node_type = 'epsilon'
            elif label in non_terminals:
                node_type = 'nonterminal'
            else:
                node_type = 'terminal'
                
            child_node = ParseTreeNode(node_id, label, node_type, parent_id)
            child_node.step_created = step_idx
            
            self.nodes[node_id] = child_node
            parent_node.children.append(child_node)
            child_ids.append(node_id)
            
            self.edges.append({
                'from': parent_id,
                'to': node_id,
                'step_created': step_idx
            })
            
        return child_ids

    def mark_processed(self, node_id, step_idx):
        node = self.nodes.get(node_id)
        if node:
            node.step_processed = step_idx

    def mark_error(self, node_id, step_idx):
        node = self.nodes.get(node_id)
        if node:
            node.type = 'error'
            node.step_processed = step_idx

    def get_vis_data(self):
        """
        Returns nodes and edges lists for vis-network.
        """
        nodes_list = [node.to_dict() for node in self.nodes.values()]
        return {
            'nodes': nodes_list,
            'edges': self.edges
        }
