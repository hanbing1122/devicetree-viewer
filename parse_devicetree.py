#!/usr/bin/env python3
"""
解析 IODeviceTree.txt → JSON，供 viewer.html 加载。
用法: python3 parse_devicetree.py <IODeviceTree.txt> [output.json]
"""
import json
import re
import sys

def is_balanced(s):
    """Check if string has balanced brackets/brackets/braces/angles."""
    pairs = {'{': '}', '[': ']', '(': ')', '<': '>'}
    stack = []
    in_string = False
    for ch in s:
        if ch == '"' and not in_string:
            in_string = True
            continue
        elif ch == '"' and in_string and (not stack or stack[-1] != '"'):
            in_string = False
            continue
        if in_string:
            continue
        if ch in '{[<(':
            stack.append(pairs[ch])
        elif ch in '}]>)':
            if not stack or stack.pop() != ch:
                return False
    return len(stack) == 0

def parse_devicetree(filepath):
    with open(filepath, 'r', encoding='utf-8', errors='replace') as f:
        lines = f.readlines()

    root = {'name': 'Root', 'class': '', 'properties': {}, 'children': []}
    stack = [{'indent': -1, 'node': root}]
    current_props = None
    multiline_key = None
    multiline_val = ''

    for line in lines:
        stripped = line.rstrip('\r\n')
        if not stripped.strip():
            continue

        # Replace | with space for clean indentation counting
        normalized = stripped.replace('|', ' ')
        indent = len(normalized) - len(normalized.lstrip())
        depth = indent // 2

        # Node start: +-o Name <class...> (may have | tree markers before +-o)
        node_match = re.match(r'[\s\|]*\+-o\s+(\S+)\s+<(.+)>', stripped)
        if node_match:
            if current_props and stack[-1]['node']:
                stack[-1]['node']['properties'].update(current_props)
                current_props = None

            name = node_match.group(1)
            class_info = node_match.group(2)

            node = {'name': name, 'class': class_info.strip(),
                    'properties': {}, 'children': []}

            while len(stack) > 1 and stack[-1]['indent'] >= indent:
                stack.pop()

            stack[-1]['node']['children'].append(node)
            stack.append({'indent': indent, 'node': node})
            continue

        # Brace start (handle multiple | tree markers)
        if re.match(r'[\s\|]*\{', stripped) and '}' not in stripped:
            current_props = {}
            multiline_key = None
            continue

        # Brace end (handle multiple | tree markers)
        if re.match(r'[\s\|]*\}', stripped):
            if current_props and stack[-1]['node']:
                stack[-1]['node']['properties'].update(current_props)
                current_props = None
            continue

        # Property line
        if current_props is not None:
            content = re.sub(r'^[\s\|]+', '', stripped)

            if multiline_key:
                multiline_val += content
                if is_balanced(multiline_val):
                    current_props[multiline_key] = multiline_val.strip()
                    multiline_key = None
                    multiline_val = ''
                continue

            if '=' in content:
                eq_idx = content.index('=')
                key = content[:eq_idx].strip().strip('"')
                val = content[eq_idx + 1:].strip()

                if not is_balanced(val):
                    multiline_key = key
                    multiline_val = val
                else:
                    current_props[key] = val

    # Final merge
    if current_props and stack[-1]['node']:
        stack[-1]['node']['properties'].update(current_props)

    return root


def main():
    if len(sys.argv) < 2:
        print(f"Usage: {sys.argv[0]} <IODeviceTree.txt> [output.json]")
        sys.exit(1)

    input_path = sys.argv[1]
    output_path = sys.argv[2] if len(sys.argv) > 2 else input_path.rsplit('.', 1)[0] + '.json'

    print(f"Parsing {input_path}...")
    tree = parse_devicetree(input_path)

    total_nodes = 0
    total_props = 0
    def count(node):
        nonlocal total_nodes, total_props
        total_nodes += 1
        total_props += len(node['properties'])
        for c in node['children']:
            count(c)
    count(tree)

    print(f"  Nodes:     {total_nodes}")
    print(f"  Properties: {total_props}")

    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(tree, f, ensure_ascii=False, indent=2)

    file_size = len(json.dumps(tree, ensure_ascii=False))
    print(f"  JSON size:  {file_size / 1024:.0f} KB")
    print(f"  Saved to:   {output_path}")


if __name__ == '__main__':
    main()
