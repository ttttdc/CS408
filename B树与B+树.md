# B 树与 B+ 树知识点总结

面向本科数据结构学习及考研、面试复习。本文以 **4 阶、互异整数键** 为贯穿示例。两种树的插入都先允许节点暂时溢出，再自底向上分裂。删除都先移除目标记录，再自底向上修复下溢。

## 1. 阶数、节点容量与根的例外

**阶 `m`** 指内部节点最多拥有的孩子数。含 `c` 个孩子的内部节点保存 `c−1` 个有序键。除根外，内部节点的孩子数在 `⌈m/2⌉` 到 `m` 之间。一个非叶根至少有两个孩子，所有叶都处在同一层。空树或只含一片叶的树单独处理。不同教材可能使用“最小度数”或不同的计键方式，先把题目给出的参数换算成节点容量。

| 节点或参数 | B 树 | B+ 树 |
| --- | --- | --- |
| 非根内部节点的容量（`m = 4`） | 2～4 个孩子，1～3 个实际键 | 2～4 个孩子，1～3 个分隔键 |
| 非根叶节点的容量 | `⌈m/2⌉−1` 到 `m−1` 个实际键，本例为 1～3 个 | 若叶最多容纳 `L` 条记录，本例约定至少 `⌈L/2⌉` 条。取 `L = 3`，即 2～3 条 |
| 根为叶时 | 可存 1～3 个实际键 | 可存 1～3 条记录 |
| 非叶根 | 2～4 个孩子 | 2～4 个孩子 |
| 空树 | 用空根表示 | 用空根表示 |

“实际键”指带记录或记录引用的键。示例为了专注树结构，只存整数键。**分隔键**用于决定走哪一个孩子。本文的 B+ 树令第 `i` 个分隔键等于其右侧紧邻子树的最小键。按下标从 0 计数就是 `key[i] = min(child[i+1])`，查找等于分隔键时走右侧。

## 2. B 树与 B+ 树的区别

| 比较项 | B 树 | B+ 树 |
| --- | --- | --- |
| 记录存放位置 | 内部节点和叶节点都可存实际记录 | 全部实际记录在叶，内部节点存分隔键和孩子链接 |
| 点查询 | 命中任一层的键即可返回 | 沿分隔键导航到叶，再查实际记录 |
| 叶分裂 | 中间的一个实际键移入父节点，离开拆分后的两片叶 | 右叶的最小键复制到父节点，实际记录仍留在右叶 |
| 内部节点分裂 | 中间实际键移入父节点 | 新右子树的最小值成为父分隔键。两片内部节点各自根据孩子重建分隔键 |
| 删除与借位 | 实际键可在父节点和孩子之间移动 | 叶间搬记录，内部节点之间搬孩子链接，再更新分隔键 |
| 有序遍历 | 依次交替遍历孩子并访问实际键 | 从最左叶沿叶链访问，每条记录输出一次 |
| 范围查询 | 定位下界后可按中序向后枚举 | 定位下界所在叶，再沿叶链顺序读取相邻记录 |

B+ 树的分隔键可能同时出现在多个内部层，也一定能在某片叶找到对应记录。只删除叶里的那条实际记录，再维护受影响的分隔键。同样的页大小下，若 B 树内部键带较大的记录或记录引用，B+ 树的内部页通常能容纳更多导航项，因此适合以页为单位读写的有序索引。所需页数还取决于键宽、页容量与数据分布。

## 3. 查找、遍历与有序查询

一个节点有 `k` 个键和 `k+1` 个孩子。B 树先判断目标是否等于节点内的某个键，再下到对应区间。B+ 树内部使用第一个**大于**目标的分隔键决定孩子下标，找不到就走最右孩子。抵达叶后，两种树都找第一个**大于或等于**目标的键并检查是否命中。

- **极值。** 沿最左或最右的孩子链接到叶，叶首键是最小值，叶尾键是最大值；空树无极值。
- **前驱与后继。** B 树在内部命中时，前驱是左邻孩子子树的最大键，后继是右邻孩子子树的最小键。若当前位置的子树中找不到，可回溯寻找祖先区间中合适的键。B+ 树可在叶内查前后记录，向右越过叶边界时沿 `next` 找后继。前驱若需跨叶，可以保留下降路径或加反向叶链接。
- **中序有序性。** B 树按 `child[0], key[0], child[1], key[1], …, child[k]` 的顺序处理。相邻子树的取值区间被键分隔，递归得到升序。B+ 树沿叶链升序遍历，内部的分隔键不参与输出。
- **范围查询。** B+ 树先定位可能包含下界的叶，在叶中找到第一个不小于下界的记录，沿叶链读到超过上界为止。下文代码包含这个过程。

## 4. 插入与分裂

先沿查找路径找到目标叶，按序插入。4 阶示例的节点最多有 3 个键，代码为临时第 4 个键预留空间。分裂把同层的一个节点拆成两个，并在父节点增加一个键和一个孩子链接。父节点溢出就继续向上分裂。原根分裂时，新建根连接左右两部分，整树升高一层。

### 4.1 B 树分裂

设节点插入后暂时有 `[a b c d]` 四个有序键。本文选较小的中间键 `b` 上移，左节点留下 `[a]`，右节点留下 `[c d]`。如果分裂的是内部节点，原来五个孩子也随键值区间分组，左节点取前两个孩子，右节点取后三个孩子。上移的 `b` 是实际键，只存于父节点。

### 4.2 B+ 树分裂

- **叶溢出。** `[a b c d]` 拆成 `[a b]` 和 `[c d]`。复制 `c` 到父节点。保留右叶中的 `c`，并把新右叶接入原叶链。
- **内部节点溢出。** 五个孩子拆成左侧两个、右侧三个。父节点用新右侧子树的最小值作分隔键，拆分后的两侧各自按其孩子重建分隔键。把数据记录留在叶层。

### 4.3 手算一 · 比较第一次分裂

都从空树依次插入 `10, 20, 30, 40`。方括号内是节点的键，B+ 树根中显示分隔键。

```text
B 树                         B+ 树
       [20]                        [30]
      /    \                      /    \
   [10]   [30 40]            [10 20] -> [30 40]
```

查找 `20` 时，B 树在根命中。B+ 树从根走到左叶才命中。查找 `30` 时，B+ 树遇到分隔键相等，走到右叶。

### 4.4 手算二 · 分裂传播至内部根

都从空树依次插入 `1` 到 `10`。插入 `10` 前，根已有四个孩子。新的叶分裂让根收到第五个孩子，于是根也分裂。

```text
B 树
                   [4]
                /       \
              [2]       [6 8]
             /   \     /  |   \
           [1]  [3]  [5] [7] [9 10]

B+ 树
                     [5]
                 /         \
               [3]         [7 9]
              /   \       /  |   \
          [1 2] [3 4] [5 6] [7 8] [9 10]
叶链顺序  [1 2] -> [3 4] -> [5 6] -> [7 8] -> [9 10]
```

B 树实际键 `4` 上移到新根。B+ 树新根的 `5` 来自右子树最左叶，实际记录 `5` 仍在 `[5 6]`。

## 5. 删除、借位与合并

删除后若非根节点低于最少键数，就发生**下溢**。从同一父节点的相邻兄弟中，优先向有余量的兄弟借位。如果两个兄弟都没有多余项，选择一个相邻兄弟合并，父节点失去一个孩子和一个键。若父节点因此下溢，继续向上修复。若根只剩一个孩子，就用该孩子替代根，整树降低一层。删空唯一叶时，把根置空。

### 5.1 B 树

- **删除位置。** 若目标在叶，直接删除。若目标是内部实际键，用左邻子树的最大键（前驱）替换它，再删除那个前驱的原位置。也可以对称地用后继。
- **向右借位。** 父节点中夹在两节点之间的实际键下移，接到下溢节点末尾。右兄弟的最小键上移填补父节点空位。若为内部节点，还把右兄弟最左孩子链接移到借入节点末尾。向左借位做镜像操作。
- **合并。** 将左节点、父节点夹在两者之间的实际键、右节点按序接成一个节点。内部节点还要拼接双方的孩子链接。父节点删掉这一个实际键和右侧孩子链接。

**手算。** 从第 4.3 节的 B 树出发，先删 `10`。左叶空了，右叶 `[30 40]` 有多余键。把父键 `20` 下移，把 `30` 上移，得到根 `[30]`、左叶 `[20]`、右叶 `[40]`。接着删 `20`，右叶处于最小占用。将父键 `30` 和右叶 `[40]` 合并到左叶。旧根失去最后一个键，新的根叶为 `[30 40]`。

### 5.2 B+ 树

- **删除位置。** 实际删除总在叶完成。即使节点删后仍满足占用下限，若子树的最小值变了，也要更新受影响的祖先分隔键。
- **叶借位。** 从相邻叶取一个边界记录。向左借取左叶最大键，向右借取右叶最小键。父节点按各子树的最新最小值更新分隔键。
- **叶合并。** 拼接两片叶的实际记录并修复 `next`。父节点去掉相应的分隔键与孩子链接。分隔键已经在叶中有对应值，无需再次插入记录。
- **内部借位与合并。** 以孩子链接为单位搬移或拼接。节点保留的分隔键由新的孩子列表重新得到，父分隔键随子树最小值更新。手算时若借助父分隔键填写内部边界，这个值仍是导航边界。

**手算。** 在第 4.3 节的 B+ 树上再插入 `50`，得到根 `[30]`、左叶 `[10 20]`、右叶 `[30 40 50]`。删 `10` 时左叶只剩 `[20]`，向右借 `30`。此后左叶为 `[20 30]`，右叶为 `[40 50]`，根分隔键改为 `[40]`。再删 `20`，右叶达到最小占用，合并得到新的根叶 `[30 40 50]`。键 `40` 全程只有一条实际记录。

### 5.3 手算三 · 叶合并引发内部借位

回到第 4.4 节由 `1` 至 `10` 构建的 B+ 树。删 `1` 后，叶 `[2]` 与 `[3 4]` 合并，左侧内部节点只剩一个孩子 `[2 3 4]`。右侧内部兄弟原有三个孩子，可以把最左孩子 `[5 6]` 借给左侧。根分隔键由 `5` 改为 `7`。

```text
                      [7]
                 /          \
               [5]          [9]
              /   \         /   \
        [2 3 4] [5 6]   [7 8] [9 10]
```

在这个结果上继续删 `2`、`3`。删 `3` 引发左侧叶合并，得到 `[4 5 6]`。此时左侧内部节点只剩一个孩子，右侧内部节点只有两个孩子，已经达到下限。把双方的孩子拼接，得到由三片叶组成的新根，分隔键为 `[7 9]`。旧根缩掉一层。按叶链扫描得到 `4 5 6 7 8 9 10`。

## 6. 复杂度、树高与页访问

树高由最小分支数限制。除根外，每个内部节点至少有 `⌈m/2⌉` 个孩子，根的分支例外只影响常数。对固定容量，顺序或随机输入都维持对数级高度。根分裂或收缩是整树高度改变的时机。

| 操作 | 固定节点容量下的时间 | 页访问角度 |
| --- | --- | --- |
| 查找、插入、删除 | 最坏 `O(h)` | 沿一条根叶路径访问，更新还可能访问每层的相邻兄弟，最坏 `O(h)` 页 |
| 分裂、借位、合并一次 | 固定容量时 `O(1)` | 每次访问常数个节点。容量可变时，数组搬移可达 `O(m)`，叶还取决于容量 `L` |
| 全树有序遍历 | `Θ(n)` | 访问覆盖全部记录所需的节点或叶页 |
| B+ 树范围查询，输出 `k` 条记录 | `O(h + k)` | 先定位下界，再访问覆盖结果的相邻叶页。若每叶装约 `L` 条记录，量级为 `O(h + 1 + k/L)` 页 |

`h` 是树高，`n` 是实际记录数。页级实现常让一个节点对应一页。增大分支数能减少树高和页访问次数。节点内若使用二分查找，可降低定位的键比较次数。分裂和借位中的数组搬移仍需单独计入。下文固定容量为 3 个常规键，教学代码用线性查找定位槽位。

## 7. 可运行实现（同一份源码支持 C11 和 C++17）

初始化 `Tree` 时选 `B_TREE` 或 `B_PLUS_TREE`。两种模式共用节点数组、下降路径和向上修复框架，在搬移实际键、分隔键和孩子链接时采用各自的规则。`n` 是节点中当前的键数，所以内部节点的有效孩子数为 `n+1`。B+ 树内部节点缓存子树最小值以便回溯时更新分隔键。`next` 在 B+ 树的叶上连接右邻叶。

插入先沿目标路径判断重复键和可能一路分裂的连续满节点数，再预留节点。预留失败时原树保持原状。每个源码分支用自己语言的分配和释放函数。树对象拥有全部节点，使用结束调用 `tree_clear`。B+ 树清理时只走孩子链接，叶链用于遍历。

```c
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#ifdef __cplusplus
#include <new>
#endif

enum { MAX_KEYS = 3 };
typedef enum { B_TREE, B_PLUS_TREE } TreeKind;
typedef enum { INSERTED, DUPLICATE, NO_MEMORY } InsertResult;

typedef struct Node {
    bool leaf;
    int n;
    int keys[MAX_KEYS + 1];
    struct Node *children[MAX_KEYS + 2];
    int minimum;
    struct Node *next;
} Node;

typedef struct {
    TreeKind kind;
    Node *root;
} Tree;

typedef struct {
    int key;
    Node *right;
} Split;

static Node *allocate_node(void) {
#ifdef __cplusplus
    return new (std::nothrow) Node;
#else
    return malloc(sizeof(Node));
#endif
}

static void release_node(Node *node) {
#ifdef __cplusplus
    delete node;
#else
    free(node);
#endif
}

static void release_reserve(Node *reserve) {
    while (reserve != NULL) {
        Node *next = reserve->next;
        release_node(reserve);
        reserve = next;
    }
}

static bool reserve_nodes(int count, Node **reserve) {
    *reserve = NULL;
    for (int i = 0; i < count; ++i) {
        Node *node = allocate_node();
        if (node == NULL) {
            release_reserve(*reserve);
            *reserve = NULL;
            return false;
        }
        node->next = *reserve;
        *reserve = node;
    }
    return true;
}

static Node *take_node(Node **reserve, bool leaf) {
    Node *node = *reserve;
    *reserve = node->next;
    node->n = 0;
    node->leaf = leaf;
    node->next = NULL;
    return node;
}

static int locate(const Node *node, int key, bool upper) {
    int i = 0;
    while (i < node->n && (node->keys[i] < key || (upper && node->keys[i] == key))) {
        ++i;
    }
    return i;
}

static bool equal_at(const Node *node, int index, int key) {
    return index < node->n && node->keys[index] == key;
}

bool tree_contains(const Tree *tree, int key) {
    const Node *node = tree->root;
    while (node != NULL) {
        bool upper = tree->kind == B_PLUS_TREE && !node->leaf;
        int i = locate(node, key, upper);
        if (node->leaf) {
            return equal_at(node, i, key);
        }
        if (!upper && equal_at(node, i, key)) {
            return true;
        }
        node = node->children[i];
    }
    return false;
}

static void refresh_separators(Node *node) {
    if (node->leaf) {
        if (node->n > 0) {
            node->minimum = node->keys[0];
        }
    } else {
        node->minimum = node->children[0]->minimum;
        for (int i = 0; i < node->n; ++i) {
            node->keys[i] = node->children[i + 1]->minimum;
        }
    }
}

/* A negative result means the key already exists. */
static int split_budget(const Tree *tree, int key) {
    const Node *node = tree->root;
    int full_suffix = 0;
    int levels = 0;
    while (node != NULL) {
        ++levels;
        full_suffix = node->n == MAX_KEYS ? full_suffix + 1 : 0;
        bool upper = tree->kind == B_PLUS_TREE && !node->leaf;
        int i = locate(node, key, upper);
        if (!upper && equal_at(node, i, key)) {
            return -1;
        }
        node = node->leaf ? NULL : node->children[i];
    }
    return full_suffix + (full_suffix == levels ? 1 : 0);
}

static void put_key(Node *node, int index, int key, Node *right) {
    for (int i = node->n; i > index; --i) {
        node->keys[i] = node->keys[i - 1];
    }
    node->keys[index] = key;
    if (!node->leaf) {
        for (int i = node->n + 1; i > index + 1; --i) {
            node->children[i] = node->children[i - 1];
        }
        node->children[index + 1] = right;
    }
    ++node->n;
}

static Split split_node(Node *node, bool plus, Node **reserve) {
    bool plus_leaf = plus && node->leaf;
    int left_count = plus_leaf ? 2 : 1;
    int first_right_key = plus_leaf ? left_count : left_count + 1;
    Node *right = take_node(reserve, node->leaf);
    right->n = node->n - first_right_key;
    for (int i = 0; i < right->n; ++i) {
        right->keys[i] = node->keys[first_right_key + i];
    }
    if (!node->leaf) {
        for (int i = 0; i <= right->n; ++i) {
            right->children[i] = node->children[first_right_key + i];
        }
    }
    Split split = {node->keys[left_count], right};
    node->n = left_count;
    if (plus_leaf) {
        right->next = node->next;
        node->next = right;
    }
    if (plus) {
        refresh_separators(node);
        refresh_separators(right);
        split.key = right->minimum;
    }
    return split;
}

static Split insert_key(Node *node, int key, bool plus, Node **reserve) {
    int i = locate(node, key, plus && !node->leaf);
    if (node->leaf) {
        put_key(node, i, key, NULL);
    } else {
        Split child = insert_key(node->children[i], key, plus, reserve);
        if (child.right != NULL) {
            put_key(node, i, child.key, child.right);
        }
    }
    if (plus) {
        refresh_separators(node);
    }
    if (node->n > MAX_KEYS) {
        return split_node(node, plus, reserve);
    }
    Split none = {0, NULL};
    return none;
}

InsertResult tree_insert(Tree *tree, int key) {
    int budget = split_budget(tree, key);
    if (budget < 0) {
        return DUPLICATE;
    }
    Node *reserve;
    if (!reserve_nodes(budget, &reserve)) {
        return NO_MEMORY;
    }
    if (tree->root == NULL) {
        tree->root = take_node(&reserve, true);
    }

    bool plus = tree->kind == B_PLUS_TREE;
    Split split = insert_key(tree->root, key, plus, &reserve);
    if (split.right != NULL) {
        Node *root = take_node(&reserve, false);
        root->children[0] = tree->root;
        put_key(root, 0, split.key, split.right);
        if (plus) {
            refresh_separators(root);
        }
        tree->root = root;
    }
    release_reserve(reserve);
    return INSERTED;
}

static int minimum_keys(const Node *node, bool plus) {
    return plus && node->leaf ? 2 : 1;
}

static void borrow_left(Node *parent, int index, bool plus) {
    Node *node = parent->children[index];
    Node *left = parent->children[index - 1];
    if (!plus || node->leaf) {
        for (int i = node->n; i > 0; --i) {
            node->keys[i] = node->keys[i - 1];
        }
        int last = left->keys[left->n - 1];
        node->keys[0] = plus ? last : parent->keys[index - 1];
        if (!plus) {
            parent->keys[index - 1] = last;
        }
    }
    if (!node->leaf) {
        for (int i = node->n + 1; i > 0; --i) {
            node->children[i] = node->children[i - 1];
        }
        node->children[0] = left->children[left->n];
    }
    --left->n;
    ++node->n;
    if (plus) {
        refresh_separators(left);
        refresh_separators(node);
    }
}

static void borrow_right(Node *parent, int index, bool plus) {
    Node *node = parent->children[index];
    Node *right = parent->children[index + 1];
    if (!plus || node->leaf) {
        int first = right->keys[0];
        node->keys[node->n] = plus ? first : parent->keys[index];
        if (!plus) {
            parent->keys[index] = first;
        }
        for (int i = 0; i + 1 < right->n; ++i) {
            right->keys[i] = right->keys[i + 1];
        }
    }
    if (!node->leaf) {
        node->children[node->n + 1] = right->children[0];
        for (int i = 0; i < right->n; ++i) {
            right->children[i] = right->children[i + 1];
        }
    }
    --right->n;
    ++node->n;
    if (plus) {
        refresh_separators(right);
        refresh_separators(node);
    }
}

static void merge_children(Node *parent, int index, bool plus) {
    Node *left = parent->children[index];
    Node *right = parent->children[index + 1];
    bool plus_leaf = plus && left->leaf;
    int offset = plus_leaf ? left->n : left->n + 1;
    if (!plus) {
        left->keys[left->n] = parent->keys[index];
    }
    if (!plus || plus_leaf) {
        for (int i = 0; i < right->n; ++i) {
            left->keys[offset + i] = right->keys[i];
        }
    }
    if (!left->leaf) {
        for (int i = 0; i <= right->n; ++i) {
            left->children[offset + i] = right->children[i];
        }
    }
    if (plus_leaf) {
        left->next = right->next;
    }
    left->n = offset + right->n;

    for (int i = index; i + 1 < parent->n; ++i) {
        parent->keys[i] = parent->keys[i + 1];
    }
    for (int i = index + 1; i < parent->n; ++i) {
        parent->children[i] = parent->children[i + 1];
    }
    --parent->n;
    release_node(right);
    if (plus) {
        refresh_separators(left);
    }
}

static void fix_underflow(Node *parent, int index, bool plus) {
    int minimum = minimum_keys(parent->children[index], plus);
    if (index > 0 && parent->children[index - 1]->n > minimum) {
        borrow_left(parent, index, plus);
    } else if (index < parent->n && parent->children[index + 1]->n > minimum) {
        borrow_right(parent, index, plus);
    } else {
        merge_children(parent, index > 0 ? index - 1 : index, plus);
    }
}

static int maximum_key(const Node *node) {
    while (!node->leaf) {
        node = node->children[node->n];
    }
    return node->keys[node->n - 1];
}

static bool erase_key(Node *node, int key, bool plus) {
    int i = locate(node, key, plus && !node->leaf);
    if (node->leaf) {
        if (!equal_at(node, i, key)) {
            return false;
        }
        for (int j = i; j + 1 < node->n; ++j) {
            node->keys[j] = node->keys[j + 1];
        }
        --node->n;
    } else {
        Node *child = node->children[i];
        if (!plus && equal_at(node, i, key)) {
            key = maximum_key(child);
            node->keys[i] = key;
        }
        if (!erase_key(child, key, plus)) {
            return false;
        }
        if (child->n < minimum_keys(child, plus)) {
            fix_underflow(node, i, plus);
        }
    }
    if (plus) {
        refresh_separators(node);
    }
    return true;
}

bool tree_erase(Tree *tree, int key) {
    Node *root = tree->root;
    if (root == NULL || !erase_key(root, key, tree->kind == B_PLUS_TREE)) {
        return false;
    }
    if (root->n == 0) {
        tree->root = root->leaf ? NULL : root->children[0];
        release_node(root);
    }
    return true;
}

static void print_b_inorder(const Node *node) {
    for (int i = 0; i < node->n; ++i) {
        if (!node->leaf) {
            print_b_inorder(node->children[i]);
        }
        printf("%d ", node->keys[i]);
    }
    if (!node->leaf) {
        print_b_inorder(node->children[node->n]);
    }
}

void tree_print(const Tree *tree) {
    const Node *node = tree->root;
    if (node == NULL) {
        return;
    }
    if (tree->kind == B_TREE) {
        print_b_inorder(node);
        return;
    }
    while (!node->leaf) {
        node = node->children[0];
    }
    for (; node != NULL; node = node->next) {
        for (int i = 0; i < node->n; ++i) {
            printf("%d ", node->keys[i]);
        }
    }
}

void print_plus_range(const Tree *tree, int low, int high) {
    const Node *leaf = tree->root;
    if (tree->kind != B_PLUS_TREE || leaf == NULL || low > high) {
        return;
    }
    while (!leaf->leaf) {
        leaf = leaf->children[locate(leaf, low, true)];
    }
    int i = locate(leaf, low, false);
    for (; leaf != NULL; leaf = leaf->next, i = 0) {
        for (; i < leaf->n; ++i) {
            if (leaf->keys[i] > high) {
                return;
            }
            printf("%d ", leaf->keys[i]);
        }
    }
}

static void clear_nodes(Node *node) {
    if (node == NULL) {
        return;
    }
    if (!node->leaf) {
        for (int i = 0; i <= node->n; ++i) {
            clear_nodes(node->children[i]);
        }
    }
    release_node(node);
}

void tree_clear(Tree *tree) {
    clear_nodes(tree->root);
    tree->root = NULL;
}

static void show(const char *label, const Tree *tree) {
    fputs(label, stdout);
    tree_print(tree);
    putchar('\n');
}

int main(void) {
    Tree b = {B_TREE, NULL};
    Tree plus = {B_PLUS_TREE, NULL};
    for (int key = 10; key <= 50; key += 10) {
        if ((key < 50 && tree_insert(&b, key) == NO_MEMORY) ||
            tree_insert(&plus, key) == NO_MEMORY) {
            fputs("Out of memory\n", stderr);
            tree_clear(&b);
            tree_clear(&plus);
            return EXIT_FAILURE;
        }
    }

    show("B after insert: ", &b);
    printf("B find 20: %s\n", tree_contains(&b, 20) ? "yes" : "no");
    tree_erase(&b, 10);
    show("B after erase 10: ", &b);
    tree_erase(&b, 20);
    show("B after erase 20: ", &b);

    show("B+ after insert: ", &plus);
    printf("B+ find 30: %s\n", tree_contains(&plus, 30) ? "yes" : "no");
    fputs("B+ range [15,45]: ", stdout);
    print_plus_range(&plus, 15, 45);
    putchar('\n');
    tree_erase(&plus, 10);
    show("B+ after erase 10: ", &plus);
    tree_erase(&plus, 20);
    show("B+ after erase 20: ", &plus);

    tree_clear(&b);
    tree_clear(&plus);
    return EXIT_SUCCESS;
}
```

选择一种语言编译即可运行两个示例。复制同一代码块，按语言保存为 `btree_demo.c` 或 `btree_demo.cpp`。

```sh
gcc -std=c11 -Wall -Wextra -Wpedantic btree_demo.c -o btree_demo
g++ -std=c++17 -Wall -Wextra -Wpedantic btree_demo.cpp -o btree_demo_cpp
```

```text
B after insert: 10 20 30 40
B find 20: yes
B after erase 10: 20 30 40
B after erase 20: 30 40
B+ after insert: 10 20 30 40 50
B+ find 30: yes
B+ range [15,45]: 20 30 40
B+ after erase 10: 20 30 40 50
B+ after erase 20: 30 40 50
```

## 8. 常考点、易错点与练习

| 考点 | 核对方法或练习 |
| --- | --- |
| 混用阶数与最小度数 | 先写最大孩子数、最大键数、非根占用下限和根例外，再判断上溢、下溢。 |
| 把 B+ 树内部相等当作查找成功 | 继续走右侧孩子到叶。手算查找根分隔键 `30`，验证第 4.3 节的路径。 |
| 分裂时混用“移走”与“复制” | 对照第 4.3 节，点数分裂前后的实际记录。B 树的上移键在父节点，B+ 树的叶上行分隔值仍有叶记录。 |
| B+ 树删后忘记更新分隔键 | 从第 4.3 节的 B+ 树先插入 `50`，再删 `30`。右叶 `[40 50]` 仍满足下限，根分隔键要改为 `40`。 |
| 兄弟在下限时仍借位 | 修复前先看同父兄弟是否有余量。若只能合并，就检查父节点是否下溢。 |
| 合并后把 B+ 树父分隔键也当记录接入叶 | 逐项核对叶内实际记录与删除前后的键集合。再核对叶链，确认被摘下的叶已绕过。 |
| 漏掉内部孩子移动和根收缩 | 复现第 5.3 节，标出被转移的孩子、更新后的分隔键以及新根。 |
| 只检查查找结果 | 用有序集合做对照，另检查每个节点的容量、所有叶的深度和 B+ 树叶链是否与树中叶序一致。加入空树、重复键、整数边界、升降序批量插入及删空整树。 |
