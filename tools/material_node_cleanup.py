"""Remove obsolete disconnected computation without touching shader outputs or controls."""
KEEP_TYPES = {'FRAME', 'VALUE', 'RGB', 'TEX_IMAGE', 'TEX_COORD', 'ATTRIBUTE', 'VERTEX_COLOR'}

def reachable(tree):
    incoming = {n:set() for n in tree.nodes}
    for link in tree.links:
        incoming[link.to_node].add(link.from_node)
    todo = [n for n in tree.nodes if n.type == 'OUTPUT_MATERIAL']
    # Retain drivers and their dependency branches, including static examples.
    if tree.animation_data:
        for fc in tree.animation_data.drivers:
            try:
                owner = tree.path_resolve(fc.data_path.rsplit('.',1)[0])
                node = getattr(owner, 'node', owner)
                if node in incoming: todo.append(node)
            except (ValueError, AttributeError): pass
    result = set()
    while todo:
        n = todo.pop()
        if n in result: continue
        result.add(n);todo.extend(incoming.get(n, ()))
    return result

def cleanup(material):
    tree = material.node_tree
    if not tree or material.library: return []
    used = reachable(tree)
    removed = [(n.name,n.bl_idname) for n in tree.nodes if n not in used and n.type not in KEEP_TYPES]
    for name, _ in removed: tree.nodes.remove(tree.nodes[name])
    return removed
