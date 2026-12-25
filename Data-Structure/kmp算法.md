# KMP 算法知识点总结

面向本科数据结构与算法学习、考研字符串模式匹配题及程序设计面试。本文统一以 0 为数组下标起点，先掌握前缀函数 `pi`，再对照考研教材常见的 `next` 与 `nextval`，最后给出 C/C++ 可运行代码。

## 1. 字符串模式匹配与 KMP

给定主串（文本串）`T` 和模式串 `P`，寻找 `P` 在 `T` 中出现的起始位置。主串长度记为 `n`，模式串长度记为 `m`。

朴素匹配（BF）逐个尝试主串中的候选起点。若在某个起点匹配失败，需要从下一个候选起点重新比较模式。当主串和模式中包含大量重复字符时，最坏可能需要 `O(nm)` 次比较。

**KMP（Knuth–Morris–Pratt）**预处理模式串自身的重复结构。发生失配时，利用已经匹配的字符，直接把模式串回退到仍可能成立的最长前后缀位置，让主串的扫描下标继续向前。

| 方法 | 预处理时间 | 匹配最坏时间 | 额外空间（不含输出） |
| --- | --- | --- | --- |
| 朴素 BF | `O(1)` | `O(nm)` | `O(1)` |
| KMP | `O(m)` | `O(n)` | `O(m)` |

因此 KMP 总时间为 `O(n+m)`。同一个模式反复匹配不同主串时，可重复使用已经建立的前缀函数或 `next` 数组。

## 2. 前缀、后缀与前缀函数

- **前缀**是从字符串开头取出的连续部分，**后缀**是到字符串末尾为止的连续部分。
- **真前缀、真后缀**的长度均小于整个字符串长度。空串可以作为长度为 0 的真前缀和真后缀（对非空串）。
- 一个字符串的相等真前后缀也称为它的边界（border）。KMP 需要知道最长边界的长度。

以 `ABAB` 为例。

| 长度 | 真前缀 | 真后缀 | 是否相等 |
| --- | --- | --- | --- |
| 0 | 空串 | 空串 | 是 |
| 1 | A | B | 否 |
| 2 | AB | AB | 是 |
| 3 | ABA | BAB | 否 |

最长相等真前后缀为 `AB`，长度为 2。

### 前缀函数 `pi`

定义 `pi[i]` 为子串 `P[0..i]` 的最长相等真前后缀长度，也常称为 LPS 数组（Longest Proper Prefix which is also Suffix）。例如 `pi[3]=2` 表示模式前 4 个字符的最长边界长度为 2。单个字符没有非空真前后缀，所以 `pi[0]=0`。

设已经匹配模式的前 `j` 个字符，即 `P[0..j)` 与主串刚刚扫描过的长度为 `j` 的后缀相等。如果接下来的字符与 `P[j]` 失配，就试图保留已匹配片段中的最长边界。这个长度正好是 `pi[j−1]`。

```text
刚刚匹配的片段     A B A B   (下一字符失配)
模式前缀           A B A B C
最长边界           A B
重新对齐               A B A B C
                         ↑
               保留末尾的 AB，从模式下标 2 继续比较
```

如果回退后仍失配，继续取更短边界，即反复执行 `j = pi[j−1]`。若已经退到 `j=0`，当前字符仍无法匹配，就让主串进入下一个字符。

## 3. 线性建立 `pi` 数组

从下标 1 开始处理模式串。计算 `pi[i]` 时，先令 `j=pi[i−1]`，这个值是前一个子串的最长相等真前后缀长度。

1. 如果 `P[i] == P[j]`，此前的边界可以延长一位，令 `j=j+1`。
2. 如果两者不相等且 `j>0`，把 `j` 更新为 `pi[j−1]`，继续尝试更短的边界。
3. 若回退到 0 后仍不相等，本轮结果为 0。最后令 `pi[i]=j`。

为什么可以按这条链逐级回退？如果存在一个更短的边界，它必须同时是已有边界的前缀与后缀。通过 `pi` 可以依次访问所有候选边界长度，先从最长者尝试，找到能够延长的第一个就是最优结果。

### 手算 · `P = ABABCABAB`

| `i` | `P[i]` | 初始 `j` | 比较及回退过程 | `pi[i]` |
| --- | --- | --- | --- | --- |
| 0 | A | — | 单个字符初始化 | 0 |
| 1 | B | 0 | B 与 A 不同 | 0 |
| 2 | A | 0 | A 与 A 相同，延长 | 1 |
| 3 | B | 1 | B 与 B 相同，延长 | 2 |
| 4 | C | 2 | C 与 A 不同，`j=pi[1]=0`，仍不同 | 0 |
| 5 | A | 0 | A 与 A 相同 | 1 |
| 6 | B | 1 | B 与 B 相同 | 2 |
| 7 | A | 2 | A 与 A 相同 | 3 |
| 8 | B | 3 | B 与 B 相同 | 4 |

最终得到 `pi = [0,0,1,2,0,1,2,3,4]`。

虽然计算中可能存在嵌套的回退循环，但 `j` 每轮最多增加 1；每次回退都会严格减小 `j`，累计的减少量受前面增加量约束。因此建立 `pi` 的总时间为 `O(m)`。

## 4. KMP 匹配过程与手算

预处理 `pi` 后，依次读取主串中的字符 `T[i]`，变量 `j` 表示当前已经匹配的模式前缀长度。

```text
j = 0
for i 从 0 到 n-1:
    while j > 0 且 T[i] != P[j]:
        j = pi[j-1]
    if T[i] == P[j]:
        j += 1
    if j == m:
        找到匹配，起点为 i-m+1
        j = pi[m-1]    // 继续搜索其他出现位置
```

上述伪代码假定模式非空。若只需第一次匹配，发现 `j==m` 即可返回。若要查找所有匹配，更新 `j` 后继续，有可能得到重叠的出现位置。

### 手算 · 模式在长主串中的首次出现

`T = ABABDABACDABABCABAB`

`P = ABABCABAB`

使用第 3 节计算的 `pi`。

| 主串下标（0 起） | 当前字符或片段 | 匹配动作 | 处理后的 `j` |
| --- | --- | --- | --- |
| 0～3 | ABAB | 依次匹配模式前四个字符 | 4 |
| 4 | D | 与模式 C 失配，`4 → 2 → 0`，仍无法匹配 | 0 |
| 5～7 | ABA | 从模式开头依次匹配 | 3 |
| 8 | C | 与模式 B 失配，`3 → 1 → 0`，仍无法匹配 | 0 |
| 9 | D | 与模式首字符 A 失配 | 0 |
| 10～18 | ABABCABAB | 依次匹配完整模式 | 9 |

第一次完整匹配的起点为 `18−9+1=10`。在下标 4、8 发生多次模式回退时，主串下标保持原位，直到这个字符处理结束，随后继续向右扫描。

### 手算 · 重叠匹配

主串 `AAAAA`，模式串 `AAA`，其 `pi=[0,1,2]`。读取到主串下标 2 时第一次完整匹配，起点 0。令 `j=pi[2]=2`，表示保留已匹配片段最后两个 A。再读一个 A，立即得到起点 1 的匹配。以相同方式得到起点 2 的匹配。因此全部出现位置为 `[0,1,2]`。如果每次完整匹配后都把 `j` 清零，便会漏掉这些重叠匹配。

## 5. `pi`、`next` 和考研教材的下标口径

不同教材可能把 `pi` 本身称为 `next`，也可能用 `next` 表示“当前字符失配后的模式下标”。理解数组项的定义比背数组名更重要。

| 数组约定 | 数组项含义 | 首项 | 与 0 起 `pi` 的关系 |
| --- | --- | --- | --- |
| 0 起前缀函数 `pi[i]` | 模式前 `i+1` 个字符的最长相等真前后缀长度 | `pi[0]=0` | — |
| 0 起失配表 `next[j]` | `P[j]` 失配后应尝试的模式下标 | `next[0]=−1` | `next[j]=pi[j−1]`（`j≥1`） |
| 1 起失配表 `next[j]` | 模式第 `j` 个字符失配后应尝试的模式位置 | `next[1]=0` | `next[j]=pi[j−2]+1`（`j≥2`） |

**同一模式 `ABABCABAB` 的三种表示。** 此处失配表只列出模式字符对应的位置，共 9 项。

| 数组 | 依次对应的各项 |
| --- | --- |
| `pi`（下标 0～8） | `0 0 1 2 0 1 2 3 4` |
| `next`（下标 0～8） | `−1 0 0 1 2 0 1 2 3` |
| `next`（位置 1～9） | `0 1 1 2 3 1 2 3 4` |

0 起 `next` 中的 `−1` 是哨兵，表示已经退过模式开头，接下来让主串前进一位，并从模式下标 0 开始比较。采用 1 起写法时，相同的哨兵值是 0。若为处理完整匹配后继续搜索而扩展 0 起失配表的长度，可另设 `next[m]=pi[m−1]`。

### 0 起 `next` 直接生成思路

初始化 `next[0]=−1`，令 `i=0`、`j=−1`。当 `j>=0` 且 `P[i]!=P[j]` 时持续执行 `j=next[j]`。若 `j=−1` 或两项匹配，就把 `i`、`j` 各增加 1，赋 `next[i]=j`。这个过程同样只在需要时尝试较短的边界。下文代码会同时生成 `next` 和优化后的 `nextval`。

## 6. `nextval` 优化

若在 `P[j]` 处发生失配，普通 `next[j]` 让模式退到 `k`。如果 `P[k] == P[j]`，那么拿同一个主串字符与 `P[k]` 再比较仍然会失配。可以直接跳过这个无效的比较，继续使用位置 `k` 的优化回退值。

在 0 起失配表的约定下，设 `k=next[j]`（`j>0`）。

- `nextval[0]=−1`。
- 当 `P[j]==P[k]` 时，令 `nextval[j]=nextval[k]`。
- 当 `P[j]!=P[k]` 时，令 `nextval[j]=k`。

### 手算 · `ABABAC`

| 模式下标 `j` | 0 | 1 | 2 | 3 | 4 | 5 |
| --- | --- | --- | --- | --- | --- | --- |
| 字符 | A | B | A | B | A | C |
| `pi` | 0 | 0 | 1 | 2 | 3 | 0 |
| 0 起 `next` | −1 | 0 | 0 | 1 | 2 | 3 |
| 0 起 `nextval` | −1 | 0 | −1 | 0 | −1 | 3 |
| 1 起 `nextval`（位置 1～6） | 0 | 1 | 0 | 1 | 0 | 4 |

例如下标 4 的字符是 A，普通 `next[4]=2`，下标 2 也是 A，因此直接使用 `nextval[2]=−1`。下标 5 的字符 C 与普通回退目标下标 3 的 B 不同，保留回退值 3。

`nextval` 只用于**已知当前字符失配**的场景。发现完整匹配后若还要找重叠出现，回退长度仍由最长边界 `pi[m−1]`（或扩展的普通 `next[m]`）决定。基础 KMP 和 `nextval` 优化的最坏时间均为 `O(n+m)`，优化主要减少了重复字符导致的无效比较。

## 7. 可运行的 C/C++ 代码

同一份代码支持 C11 和 C++17，包含以下函数。

| 函数 | 功能 |
| --- | --- |
| `kmp_build_pi` | 在调用方提供的长度为 `m` 的数组中生成 `pi`。 |
| `kmp_find_first` | 使用 `pi` 查找第一次匹配，区分成功、未找到、内存分配失败。 |
| `kmp_find_all` | 使用 `pi` 统计全部匹配，包括重叠匹配，同时记录调用方能够容纳的起始位置。 |
| `kmp_build_next_tables` | 直接生成 0 起、首项为 −1 的 `next` 和 `nextval`。 |
| `kmp_find_with_nextval` | 使用预先建立的 `nextval` 查找第一次匹配。 |

代码直接接收带显式长度的字节序列，因此可以包含 `\0` 字节。若处理 UTF-8 文本，返回的是字节下标。模式为空时，首次匹配位置为 0，全部出现位置定义为主串的 `n+1` 个边界（从 0 到 n）。未找到匹配时，首次匹配函数的输出位置不变。

`kmp_find_all` 的输出数组容量可小于实际匹配数，它保存最早的若干位置并返回完整数量。只统计数量时，可传入空的结果数组和 0 容量。调用方应提供有效输入、输出长度及独立内存区域。预处理数组由匹配函数分配时会在用完后及时释放。生成带哨兵的 `next` 表使用 `ptrdiff_t` 存储 −1，非空模式长度须能由该类型表示。

```c
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#ifdef __cplusplus
#include <new>
#endif

/* Advance a matched prefix by one character. Before the call, j < m. */
static size_t advance_prefix(const char *pattern, const size_t *pi,
                             size_t j, char ch) {
    while (j > 0 && pattern[j] != ch) {
        j = pi[j - 1];
    }
    if (pattern[j] == ch) {
        ++j;
    }
    return j;
}

void kmp_build_pi(const char *pattern, size_t m, size_t *pi) {
    if (m == 0) {
        return;
    }
    pi[0] = 0;
    for (size_t i = 1; i < m; ++i) {
        pi[i] = advance_prefix(pattern, pi, pi[i - 1], pattern[i]);
    }
}

static size_t *new_pi(const char *pattern, size_t m) {
    if (m > SIZE_MAX / sizeof(size_t)) {
        return NULL;
    }
#ifdef __cplusplus
    size_t *pi = new (std::nothrow) size_t[m];
#else
    size_t *pi = malloc(m * sizeof *pi);
#endif
    if (pi != NULL) {
        kmp_build_pi(pattern, m, pi);
    }
    return pi;
}

static void delete_pi(size_t *pi) {
#ifdef __cplusplus
    delete[] pi;
#else
    free(pi);
#endif
}

typedef enum {
    KMP_FOUND,
    KMP_NOT_FOUND,
    KMP_NO_MEMORY
} KmpStatus;

KmpStatus kmp_find_first(const char *text, size_t n, const char *pattern,
                         size_t m, size_t *position) {
    if (m == 0) {
        *position = 0;
        return KMP_FOUND;
    }
    if (m > n) {
        return KMP_NOT_FOUND;
    }
    size_t *pi = new_pi(pattern, m);
    if (pi == NULL) {
        return KMP_NO_MEMORY;
    }

    size_t j = 0;
    for (size_t i = 0; i < n; ++i) {
        j = advance_prefix(pattern, pi, j, text[i]);
        if (j == m) {
            *position = i - (m - 1);
            delete_pi(pi);
            return KMP_FOUND;
        }
    }
    delete_pi(pi);
    return KMP_NOT_FOUND;
}

bool kmp_find_all(const char *text, size_t n, const char *pattern, size_t m,
                  size_t *positions, size_t capacity, size_t *total) {
    if (m == 0) {
        if (n == SIZE_MAX) {
            return false;
        }
        size_t count = n + 1;
        size_t saved = capacity < count ? capacity : count;
        for (size_t i = 0; i < saved; ++i) {
            positions[i] = i;
        }
        *total = count;
        return true;
    }
    if (m > n) {
        *total = 0;
        return true;
    }
    size_t *pi = new_pi(pattern, m);
    if (pi == NULL) {
        return false;
    }

    size_t j = 0;
    size_t count = 0;
    for (size_t i = 0; i < n; ++i) {
        j = advance_prefix(pattern, pi, j, text[i]);
        if (j == m) {
            if (count < capacity) {
                positions[count] = i - (m - 1);
            }
            ++count;
            j = pi[m - 1];
        }
    }
    delete_pi(pi);
    *total = count;
    return true;
}

bool kmp_build_next_tables(const char *pattern, size_t m,
                           ptrdiff_t *next, ptrdiff_t *nextval) {
    if (m == 0) {
        return true;
    }
    if (m > (size_t)PTRDIFF_MAX) {
        return false;
    }
    size_t i = 0;
    ptrdiff_t j = -1;
    next[0] = -1;
    nextval[0] = -1;

    while (i + 1 < m) {
        while (j >= 0 && pattern[i] != pattern[(size_t)j]) {
            j = next[(size_t)j];
        }
        ++i;
        ++j;
        next[i] = j;
        if (pattern[i] == pattern[(size_t)j]) {
            nextval[i] = nextval[(size_t)j];
        } else {
            nextval[i] = j;
        }
    }
    return true;
}

bool kmp_find_with_nextval(const char *text, size_t n, const char *pattern,
                           size_t m, const ptrdiff_t *nextval,
                           size_t *position) {
    if (m == 0) {
        *position = 0;
        return true;
    }
    if (m > n || m > (size_t)PTRDIFF_MAX) {
        return false;
    }
    size_t i = 0;
    ptrdiff_t j = 0;
    ptrdiff_t length = (ptrdiff_t)m;
    while (i < n && j < length) {
        if (j == -1 || text[i] == pattern[(size_t)j]) {
            ++i;
            ++j;
        } else {
            j = nextval[(size_t)j];
        }
    }
    if (j == length) {
        *position = i - m;
        return true;
    }
    return false;
}

static void print_pi(const size_t *pi, size_t m) {
    printf("pi:");
    for (size_t i = 0; i < m; ++i) {
        printf(" %zu", pi[i]);
    }
    putchar('\n');
}

static void print_next(const char *label, const ptrdiff_t *next, size_t m) {
    printf("%s", label);
    for (size_t i = 0; i < m; ++i) {
        printf(" %td", next[i]);
    }
    putchar('\n');
}

int main(void) {
    const char text[] = "ABABDABACDABABCABAB";
    const char pattern[] = "ABABCABAB";
    size_t n = sizeof text - 1;
    size_t m = sizeof pattern - 1;
    size_t pi[sizeof pattern - 1];
    ptrdiff_t next[sizeof pattern - 1], nextval[sizeof pattern - 1];

    kmp_build_pi(pattern, m, pi);
    print_pi(pi, m);
    if (!kmp_build_next_tables(pattern, m, next, nextval)) {
        return EXIT_FAILURE;
    }
    print_next("next:", next, m);

    size_t position;
    KmpStatus status = kmp_find_first(text, n, pattern, m, &position);
    if (status == KMP_FOUND) {
        printf("First match: %zu\n", position);
    } else if (status == KMP_NOT_FOUND) {
        puts("No match");
    } else {
        return EXIT_FAILURE;
    }
    if (kmp_find_with_nextval(text, n, pattern, m, nextval, &position)) {
        printf("First match with nextval: %zu\n", position);
    }

    size_t positions[3], total;
    if (!kmp_find_all("AAAAA", 5, "AAA", 3, positions, 3, &total)) {
        return EXIT_FAILURE;
    }
    printf("Overlap positions:");
    for (size_t i = 0; i < total && i < 3; ++i) {
        printf(" %zu", positions[i]);
    }
    putchar('\n');

    const char optimized[] = "ABABAC";
    ptrdiff_t ordinary[6], optimized_next[6];
    if (!kmp_build_next_tables(optimized, 6, ordinary, optimized_next)) {
        return EXIT_FAILURE;
    }
    print_next("ABABAC next:", ordinary, 6);
    print_next("ABABAC nextval:", optimized_next, 6);
    return EXIT_SUCCESS;
}
```

将同一份源码保存为 `kmp.c` 或 `kmp.cpp`，任选一种语言编译运行。

```sh
gcc -std=c11 -Wall -Wextra -Wpedantic kmp.c -o kmp
g++ -std=c++17 -Wall -Wextra -Wpedantic kmp.cpp -o kmp_cpp
```

```text
pi: 0 0 1 2 0 1 2 3 4
next: -1 0 0 1 2 0 1 2 3
First match: 10
First match with nextval: 10
Overlap positions: 0 1 2
ABABAC next: -1 0 0 1 2 3
ABABAC nextval: -1 0 -1 0 -1 3
```

## 8. 延伸应用与常见题目

### 8.1 重复子串判定

设非空字符串长度为 `m`，整个串的最长相等真前后缀长度为 `b=pi[m−1]`。候选最短周期长度为 `p=m−b`。若 `p<m` 且 `m % p == 0`，则字符串可以由长度为 `p` 的子串重复组成。

例如 `ababab` 的 `pi=[0,0,1,2,3,4]`，`m=6`、`b=4`、`p=2`，可由 `ab` 重复三次组成。`ababa` 虽然也具有长度为 2 的候选周期，但长度 5 不能整除 2，也无法由一个更短子串完整重复得到。

### 8.2 其他练习题

| 题目（LeetCode 题号） | 主要思路 |
| --- | --- |
| 找出字符串中第一个匹配项的下标（28） | `pi` 预处理和首次匹配。 |
| 重复的子字符串（459） | 利用最长边界和周期判断整除。 |
| 最长快乐前缀（1392） | `pi[m−1]` 即所需真前后缀长度。 |
| 最短回文串（214） | 对 `s + 分隔符 + reverse(s)` 求前缀函数，最后一项给出原串最长回文前缀长度。分隔符应在原串中不存在，或使用额外的标记表示。 |
| 重叠模式匹配 | 每次命中后保留最长可匹配前缀，继续查所有出现位置。 |

## 9. 考研常见问法与易错点

| 问题 | 核对方法 |
| --- | --- |
| 手算 `next` 或 `nextval` | 先确认题目下标从 0 还是 1 开始，以及要求边界长度还是失配后模式下标。 |
| 把整个串算作自己的真前缀 | 真前后缀长度必须小于被处理的子串长度。`pi[i] ≤ i`。 |
| 失配时回退到 `pi[j]` | 已匹配的是 `j` 个字符，正确回退值为 `pi[j−1]`。 |
| 失配时总让主串前进 | 在 `j>0` 时先回退模式，并用同一个主串字符重新比较。 |
| 完整匹配后继续访问 `P[m]` | 匹配一次后返回，或先令 `j=pi[m−1]` 再读下一字符。 |
| 全部匹配时漏掉重叠 | 用 `AAAAA` 和 `AAA` 自测，输出应为 0、1、2。 |
| 对相等字符错误使用 `nextval` | 只有已知失配时才可以跳过相同的待比较字符。 |
| 模式为空或比主串长 | 在分配、访问模式、计算下标以前处理相应边界。 |
| 将 `next[0]=−1` 存入无符号类型 | 带负哨兵的写法应用有符号下标。若选择 `size_t`，可以使用 `pi` 的纯长度约定。 |

自测时，可用朴素逐起点匹配作为对照。重点覆盖重复字符、无匹配、整串相等、多个或重叠匹配、空串、单字符，以及存在多次连续失配回退的模式。考研手算时先注明数组定义，再填写前缀或回退位置。
