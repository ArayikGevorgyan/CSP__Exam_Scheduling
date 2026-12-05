import networkx as nx
import matplotlib.pyplot as plt
from pathlib import Path
import argparse

EXAMS = {'AI': 45, 'Math': 35, 'Networks': 25, 'Databases': 30,
         'Systems': 20, 'Statistics': 40}
ROOMS = {'R1': 50, 'R2': 35}
GROUPS = [('AI', 'Math', 'Statistics'), ('AI', 'Networks'),
          ('Math', 'Databases'), ('Networks', 'Systems'),
          ('Databases', 'Statistics')]

def conflict_graph(exams, groups):
    g = nx.Graph()
    g.add_nodes_from(exams)
    for group in groups:
        for i, a in enumerate(group):
            for b in group[i+1:]:
                g.add_edge(a, b)
    return g

def room_flow(exams, rooms, batch):
    g = nx.DiGraph()
    g.add_nodes_from(['source', 'sink'])
    for e in batch:
        g.add_edge('source', ('exam', e), capacity=1)
        for r, seats in rooms.items():
            if exams[e] <= seats:
                g.add_edge(('exam', e), ('room', r), capacity=1)
    for r in rooms:
        g.add_edge(('room', r), 'sink', capacity=1)
    value, flow = nx.maximum_flow(g, 'source', 'sink',
                                 flow_func=nx.algorithms.flow.edmonds_karp)
    matching = {e: r for e in batch for r in rooms
                if flow[('exam', e)].get(('room', r), 0)}
    return value, matching, g, flow

def solve(exams, rooms, groups, max_slots=None):
    graph = conflict_graph(exams, groups)
    if not exams:
        return {}, 0, []
    if not rooms or any(n > max(rooms.values()) for n in exams.values()):
        return None, None, []
    attempts = []
    for k in range(1, min(len(exams), max_slots or len(exams))+1):
        assigned = {}; visits = 0
        def search(domains):
            nonlocal visits
            visits += 1
            if not domains:
                return assigned.copy()
            e = min(domains, key=lambda x: (len(domains[x]),
                    -sum(y in domains for y in graph[x]), x))
            for s in sorted(domains[e]):
                batch = [x for x in assigned if assigned[x] == s] + [e]
                if room_flow(exams, rooms, batch)[0] != len(batch):
                    continue
                assigned[e] = s
                remaining = {x: d - ({s} if x in graph[e] else set())
                             for x, d in domains.items() if x != e}
                if all(remaining.values()):
                    result = search(remaining)
                    if result is not None:
                        return result
                del assigned[e]
            return None
        result = search({e: set(range(1, k+1)) for e in exams})
        attempts.append((k, visits, result is not None))
        if result is not None:
            schedule = {}
            for s in range(1, k+1):
                batch = [e for e in result if result[e] == s]
                _, matching, _, _ = room_flow(exams, rooms, batch)
                schedule.update({e: (s, r) for e, r in matching.items()})
            return schedule, k, attempts
    return None, None, attempts

def validate(schedule, exams, rooms, groups):
    if schedule is None or set(schedule) != set(exams):
        return False
    if len(set(schedule.values())) != len(exams):
        return False
    if any(s < 1 or r not in rooms or exams[e] > rooms[r]
           for e, (s, r) in schedule.items()):
        return False
    return all(schedule[a][0] != schedule[b][0]
               for a, b in conflict_graph(exams, groups).edges)

def visualize(schedule, exams, rooms, groups, out):
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    graph = conflict_graph(exams, groups)
    fig, ax = plt.subplots(figsize=(7, 4))
    nx.draw_networkx(graph, nx.spring_layout(graph, seed=12), ax=ax,
                     node_color=[schedule[e][0] for e in graph], cmap=plt.cm.Set2,
                     node_size=1800, font_size=9)
    ax.set_title('Exam conflict graph (color = assigned slot)'); ax.axis('off')
    fig.tight_layout(); fig.savefig(out/'conflicts.png', dpi=180); plt.close(fig)
    s = min(s for s, r in schedule.values())
    batch = [e for e in schedule if schedule[e][0] == s]
    _, _, g, flow = room_flow(exams, rooms, batch)
    pos = {'source': (0, 0), 'sink': (3, 0)}
    for i,e in enumerate(batch): pos[('exam',e)] = (1, i-(len(batch)-1)/2)
    for i,r in enumerate(rooms): pos[('room',r)] = (2, i-(len(rooms)-1)/2)
    fig, ax = plt.subplots(figsize=(8, 3.5))
    nx.draw_networkx(g, pos, ax=ax, labels={n:n[1] if isinstance(n,tuple) else n for n in g}, node_size=1500, node_color='#dbeafe', arrowsize=18, font_size=9)
    nx.draw_networkx_edge_labels(g,pos,edge_labels={(a,b):f'{flow[a][b]}/1' for a,b in g.edges},ax=ax,font_size=9)
    ax.set_title(f'Slot {s}: room allocation (flow / capacity)'); ax.axis('off')
    fig.tight_layout(); fig.savefig(out/'flow.png',dpi=180); plt.close(fig)
    fig, ax = plt.subplots(figsize=(7, 2.7)); ax.axis('off')
    slots = sorted({s for s,r in schedule.values()})
    rows = [[str(s)]+[next((e for e,v in schedule.items() if v==(s,r)), '—') for r in rooms] for s in slots]
    t=ax.table(cellText=rows,colLabels=['Slot']+list(rooms),loc='center',cellLoc='center'); t.scale(1,2); ax.set_title('Optimized timetable')
    fig.tight_layout(); fig.savefig(out/'timetable.png',dpi=180); plt.close(fig)

def tests():
    s,k,a=solve(EXAMS,ROOMS,GROUPS); assert k==3 and validate(s,EXAMS,ROOMS,GROUPS)
    assert solve(EXAMS,ROOMS,GROUPS,2)[0] is None
    assert solve({'X':60},ROOMS,[])[0] is None
    assert solve({'X':45,'Y':40},ROOMS,[])[1]==2
    assert solve({'X':20,'Y':20},ROOMS,[])[1]==1
    assert not validate({'X':(1,'R1'),'Y':(1,'R1')},{'X':20,'Y':20},ROOMS,[])
    print('6 tests passed')

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--out',default='results'); args=p.parse_args()
    tests(); schedule,k,attempts=solve(EXAMS,ROOMS,GROUPS)
    print('Attempts (slots, search calls, feasible):',attempts)
    print('Optimal slots:',k)
    for e,(s,r) in sorted(schedule.items(),key=lambda item:item[1]): print(f'Slot {s}: {e} in {r}')
    visualize(schedule,EXAMS,ROOMS,GROUPS,args.out)
