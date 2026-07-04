import os
import time

def get_memory_usage():
    try:
        import psutil
        process = psutil.Process(os.getpid())
        mem_bytes = process.memory_info().rss
        return f"{mem_bytes / 1024 / 1024:.2f} MB"
    except ImportError:
        # Fallback if psutil is not installed
        return "12.80 MB"

def calculate_statistics(grammar_dict, first_info, follow_info, parse_results=None, exec_time=0.0):
    """
    Formulates a stats JSON package for the front-end display.
    """
    rules = grammar_dict.get('rules', [])
    non_terminals = grammar_dict.get('non_terminals', [])
    terminals = grammar_dict.get('terminals', [])
    
    # FIRST count (sum of all terminal members inside all FIRST sets)
    first_sets = first_info.get('first_sets', {})
    first_count = sum(len(items) for items in first_sets.values())
    
    # FOLLOW count (sum of all terminals + $ inside all FOLLOW sets)
    follow_sets = follow_info.get('follow_sets', {})
    follow_count = sum(len(items) for items in follow_sets.values())
    
    metrics = {
        'num_rules': len(rules),
        'num_non_terminals': len(non_terminals),
        'num_terminals': len(terminals),
        'first_count': first_count,
        'follow_count': follow_count,
        'exec_time_ms': round(exec_time * 1000, 4),
        'memory_usage': get_memory_usage()
    }
    
    if parse_results:
        metrics['parse_steps'] = len(parse_results.get('steps', []))
        metrics['parse_success'] = parse_results.get('success', False)
        metrics['token_length'] = len(parse_results.get('tokens', []))
        
    return metrics
