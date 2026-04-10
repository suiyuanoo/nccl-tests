#!/usr/bin/env python3
"""
Tianshu Platform Adaptation Script for nccl-tests

This script applies necessary modifications to the original nccl-tests source
code to make it compatible with the Tianshu platform toolchain.

Specifically, it fixes issues that prevent successful compilation with clang++,
including:
- Removal of weak symbol pragmas not supported or problematic on this platform
- Replacement of function pointer declarations for test engines
- Injection of explicit engine bindings
- Fixing std::max usage to comply with C++ standard requirements

This script should be executed inside the src/ directory of nccl-tests.

After running, rebuild the project:
    cd .. && make clean && make -j
"""

import os
import re

def fix_file(filename, engine_var):
    with open(filename, 'r') as f:
        lines = f.readlines()

    # 1. Remove all '#pragma weak ncclTestEngine=' lines
    lines = [l for l in lines if not re.match(r'^\s*#pragma\s+weak\s+ncclTestEngine=', l)]

    # 2. Remove all 'extern "C" int (*ncclTestEngine)' declarations (may span multiple lines)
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

    # 3. Remove existing 'struct testEngine ncclTestEngine =' definitions if present
    lines = [l for l in lines if not re.match(r'^\s*struct\s+testEngine\s+ncclTestEngine\s*=', l)]

    # 4. Locate the end of the original engine struct and insert new binding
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

    # Insert explicit engine binding
    lines.insert(insert_pos, f'struct testEngine ncclTestEngine = {engine_var};\n')
    print(f"Fixed {filename}")

    with open(filename, 'w') as f:
        f.writelines(lines)

def fix_max(file):
    with open(file, 'r') as f:
        content = f.read()

    # Ensure <algorithm> is included for std::max
    if '#include <algorithm>' not in content:
        content = '#include <algorithm>\n' + content

    # Replace max(...) with std::max(...)
    content = re.sub(r'\bmax\(', 'std::max(', content)

    # Clean up duplicate std:: prefixes (e.g., std::std::max)
    content = re.sub(r'(std::)+', 'std::', content)

    with open(file, 'w') as f:
        f.write(content)

    print(f"Fixed max in {file}")

# Mapping: filename (without .cu) -> corresponding engine variable name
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

# Process each test file
for f in os.listdir('.'):
    if f.endswith('.cu') and f not in ('common.cu', 'util.cu'):
        base = f[:-3]
        if base in engine_map:
            fix_file(f, engine_map[base])
        else:
            print(f"Skipping {f}")

# Fix std::max usage in shared files
fix_max('common.cu')
fix_max('util.cu')

print("\nDone. Now run: cd .. && make clean && make -j")