#!/usr/bin/env python3
import os
import re

def fix_file(filename, engine_var):
    with open(filename, 'r') as f:
        lines = f.readlines()

    # 1. 删除所有 #pragma weak 行
    lines = [l for l in lines if not re.match(r'^\s*#pragma\s+weak\s+ncclTestEngine=', l)]

    # 2. 删除所有 extern "C" int (*ncclTestEngine) 行（可能跨行）
    new_lines = []
    skip = False
    for l in lines:
        if skip:
            if ';' in l:
                skip = False
            continue
        if re.match(r'^\s*extern\s+"C"\s+int\s+\(\*ncclTestEngine\)', l):
            if ';' not in l:
                skip = True
            continue
        new_lines.append(l)
    lines = new_lines

    # 3. 删除所有已存在的 struct testEngine ncclTestEngine = 定义（如果有）
    lines = [l for l in lines if not re.match(r'^\s*struct\s+testEngine\s+ncclTestEngine\s*=', l)]

    # 4. 找到原始 engine 结构体定义结束位置并插入新定义
    in_struct = False
    brace_count = 0
    insert_pos = -1
    for i, l in enumerate(lines):
        if re.search(rf'struct\s+testEngine\s+{re.escape(engine_var)}\s*=\s*{{', l):
            in_struct = True
            brace_count = 1
        elif in_struct:
            brace_count += l.count('{') - l.count('}')
            if brace_count == 0 and '}' in l:
                insert_pos = i + 1
                break

    if insert_pos == -1:
        print(f"Warning: {filename}: could not find {engine_var}")
        with open(filename, 'w') as f:
            f.writelines(lines)
        return

    lines.insert(insert_pos, f'struct testEngine ncclTestEngine = {engine_var};\n')
    print(f"Fixed {filename}")

    with open(filename, 'w') as f:
        f.writelines(lines)

def fix_max(file):
    with open(file, 'r') as f:
        content = f.read()
    if '#include <algorithm>' not in content:
        content = '#include <algorithm>\n' + content
    content = re.sub(r'\bmax\(', 'std::max(', content)
    content = re.sub(r'(std::)+', 'std::', content)
    with open(file, 'w') as f:
        f.write(content)
    print(f"Fixed max in {file}")

# 映射：文件名（不含.cu） -> engine 变量名
engine_map = {
    'all_reduce': 'allReduceEngine',
    'all_gather': 'allGatherEngine',
    'reduce_scatter': 'reduceScatterEngine',
    'hypercube': 'hyperCubeEngine',
    'alltoall': 'alltoAllEngine',
    'sendrecv': 'sendRecvEngine',
    'broadcast': 'broadcastEngine',
    'reduce': 'reduceEngine',
    'scatter': 'scatterEngine',
    'gather': 'gatherEngine',
}

# 处理每个测试文件
for f in os.listdir('.'):
    if f.endswith('.cu') and f not in ('common.cu', 'util.cu'):
        base = f[:-3]
        if base in engine_map:
            fix_file(f, engine_map[base])
        else:
            print(f"Skipping {f}")

# 修复 common.cu 和 util.cu 的 max
fix_max('common.cu')
fix_max('util.cu')

print("\nDone. Now run: cd .. && make clean && make -j")