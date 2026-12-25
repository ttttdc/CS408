"""用 Tkinter 对照演示 BST、AVL 树、红黑树和 B 树。Python 3.10+。"""

from __future__ import annotations

import re
import tkinter as tk
from bisect import bisect_left
from collections.abc import Callable
from dataclasses import dataclass, field
from math import ceil
from tkinter import font, ttk


Step = Callable[[str, tuple[int, ...]], None]


def skip_step(message: str, focus: tuple[int, ...] = ()) -> None:
    """独立使用数据结构时可以省略可视化回调。"""


@dataclass(eq=False, slots=True)
class BinaryNode:
    key: int
    left: BinaryNode | None = None
    right: BinaryNode | None = None
    parent: BinaryNode | None = None
    height: int = 1
    red: bool = False


@dataclass(frozen=True, slots=True, eq=False)
class ViewNode:
    keys: tuple[int, ...]
    children: tuple[ViewNode | None, ...]
    red: bool | None = None
    balance: int | None = None


class BinarySearchTree:
    def __init__(self) -> None:
        self.nil = None
        self.root = self.nil

    def _locate(self, key: int, path: list | None = None) -> BinaryNode | None:
        node = self.root
        while node is not self.nil:
            if path is not None:
                path.append((node.key,))
            if key == node.key:
                return node
            node = node.left if key < node.key else node.right
        return self.nil

    def search(self, key: int) -> tuple[bool, tuple[tuple[int, ...], ...]]:
        path = []
        found = self._locate(key, path) is not self.nil
        return found, tuple(path)

    def insert(self, key: int, emit: Step = skip_step) -> bool:
        parent = self.nil
        node = self.root
        while node is not self.nil:
            parent = node
            if key == node.key:
                return False
            node = node.left if key < node.key else node.right

        new = BinaryNode(key, self.nil, self.nil, parent, red=self.nil is not None)
        if parent is self.nil:
            self.root = new
            message = f"将 {key} 插入为根节点"
        elif key < parent.key:
            parent.left = new
            message = f"将 {key} 插入为 {parent.key} 的左子节点"
        else:
            parent.right = new
            message = f"将 {key} 插入为 {parent.key} 的右子节点"
        emit(message, (key,))
        self._after_insert(new, emit)
        return True

    def delete(self, key: int, emit: Step = skip_step) -> bool:
        node = self._locate(key)
        if node is self.nil:
            return False

        if node.left is not self.nil and node.right is not self.nil:
            successor = node.right
            while successor.left is not self.nil:
                successor = successor.left
            node.key = successor.key
            node = successor
            message = f"用中序后继 {node.key} 替换 {key}，移除后继原位置"
            focus = (node.key,)
        else:
            message = f"移除节点 {key}"
            focus = ()
        child = node.left if node.left is not self.nil else node.right
        self._replace(node, child)
        if not focus and child is not self.nil:
            message += f"，接上子节点 {child.key}"
            focus = (child.key,)
        emit(message, focus)
        self._after_delete(node, child, emit)
        return True

    def _after_insert(self, node: BinaryNode, emit: Step) -> None:
        pass

    def _after_delete(self, removed: BinaryNode, child: BinaryNode | None, emit: Step) -> None:
        pass

    def _replace(self, node: BinaryNode, replacement: BinaryNode | None) -> None:
        """替换父节点到子树的链接，同时维护反向链接。"""
        parent = node.parent
        if parent is self.nil:
            self.root = replacement
        elif parent.left is node:
            parent.left = replacement
        else:
            parent.right = replacement
        if replacement is not None:
            replacement.parent = parent

    def _rotate(self, node: BinaryNode, left: bool) -> BinaryNode:
        if left:
            pivot = node.right
            middle = pivot.left
            node.right = middle
            pivot.left = node
        else:
            pivot = node.left
            middle = pivot.right
            node.left = middle
            pivot.right = node
        self._replace(node, pivot)
        node.parent = pivot
        if middle is not self.nil:
            middle.parent = node
        return pivot

    def snapshot(self) -> ViewNode | None:
        if self.root is self.nil:
            return None

        # 迭代后序遍历，退化成链的 BST 也能绘制。
        show_balance = isinstance(self, AVLTree)
        show_color = isinstance(self, RedBlackTree)
        pending = [(self.root, False)]
        views = {}
        while pending:
            node, expanded = pending.pop()
            if not expanded:
                pending.append((node, True))
                for child in (node.right, node.left):
                    if child is not self.nil:
                        pending.append((child, False))
                continue

            left, left_height = views.pop(node.left, (None, 0))
            right, right_height = views.pop(node.right, (None, 0))
            view = ViewNode(
                (node.key,), (left, right),
                red=node.red if show_color else None,
                balance=left_height - right_height if show_balance else None,
            )
            views[node] = view, 1 + max(left_height, right_height)
        return views[self.root][0]


class AVLTree(BinarySearchTree):
    @staticmethod
    def _height(node: BinaryNode | None) -> int:
        return node.height if node else 0

    def _refresh(self, node: BinaryNode) -> None:
        node.height = 1 + max(self._height(node.left), self._height(node.right))

    def _balance(self, node: BinaryNode) -> int:
        return self._height(node.left) - self._height(node.right)

    def _turn(self, node: BinaryNode, left: bool, emit: Step) -> BinaryNode:
        pivot = self._rotate(node, left)
        self._refresh(node)
        self._refresh(pivot)
        emit(f"围绕 {node.key} {'左旋' if left else '右旋'}", (node.key, pivot.key))
        return pivot

    def _rebalance(self, node: BinaryNode | None, emit: Step) -> None:
        while node is not None:
            self._refresh(node)
            balance = self._balance(node)
            if balance > 1:
                if self._balance(node.left) < 0:
                    self._turn(node.left, True, emit)
                node = self._turn(node, False, emit)
            elif balance < -1:
                if self._balance(node.right) > 0:
                    self._turn(node.right, False, emit)
                node = self._turn(node, True, emit)
            node = node.parent

    def _after_insert(self, node: BinaryNode, emit: Step) -> None:
        self._rebalance(node.parent, emit)

    def _after_delete(self, removed: BinaryNode, child: BinaryNode | None, emit: Step) -> None:
        self._rebalance(removed.parent, emit)


class RedBlackTree(BinarySearchTree):
    def __init__(self) -> None:
        # 空叶子共享一个黑色哨兵，删除修复可从哨兵回溯父节点。
        self.nil = BinaryNode(0, height=0)
        self.nil.left = self.nil.right = self.nil.parent = self.nil
        self.root = self.nil

    def _after_insert(self, node: BinaryNode, emit: Step) -> None:
        while node.parent.red:
            parent = node.parent
            grandparent = parent.parent
            on_left = grandparent.left is parent
            uncle = grandparent.right if on_left else grandparent.left

            if uncle.red:
                parent.red = uncle.red = False
                grandparent.red = True
                emit("父节点和叔节点变黑，祖父节点变红", (parent.key, uncle.key, grandparent.key))
                node = grandparent
                continue

            if (parent.left is node) != on_left:
                self._rotate(parent, left=on_left)
                emit("先旋转父节点，使插入路径转为同向", (parent.key, node.key))
                node, parent = parent, node
            parent.red = False
            grandparent.red = True
            self._rotate(grandparent, left=not on_left)
            emit("旋转祖父节点并重新着色", (parent.key, grandparent.key))

        if self.root.red:
            self.root.red = False
            emit("将根节点着为黑色", (self.root.key,))

    def _after_delete(self, removed: BinaryNode, child: BinaryNode, emit: Step) -> None:
        if removed.red:
            return
        node = child
        while node is not self.root and not node.red:
            parent = node.parent
            on_left = parent.left is node
            sibling = parent.right if on_left else parent.left
            if sibling.red:
                sibling.red = False
                parent.red = True
                self._rotate(parent, left=on_left)
                emit("兄弟节点为红色，旋转父节点并重新着色", (parent.key, sibling.key))
                sibling = parent.right if on_left else parent.left

            near = sibling.left if on_left else sibling.right
            far = sibling.right if on_left else sibling.left
            if not near.red and not far.red:
                sibling.red = True
                node = parent
                emit("兄弟节点变红，向上一层继续修复", (parent.key, sibling.key))
                continue

            if not far.red:
                near.red = False
                sibling.red = True
                self._rotate(sibling, left=not on_left)
                emit("旋转兄弟节点并重新着色", (sibling.key, near.key))
                sibling = parent.right if on_left else parent.left
                far = sibling.right if on_left else sibling.left

            sibling.red = parent.red
            parent.red = far.red = False
            self._rotate(parent, left=on_left)
            emit("旋转父节点并重新着色，恢复黑高", (parent.key, sibling.key, far.key))
            node = self.root

        if node.red:
            node.red = False
            emit("将替代节点着为黑色，恢复黑高", (node.key,))


@dataclass(slots=True)
class BNode:
    keys: list[int] = field(default_factory=list)
    children: list[BNode] = field(default_factory=list)


class BTree:
    def __init__(self, min_degree: int = 2) -> None:
        if not isinstance(min_degree, int) or min_degree < 2:
            raise ValueError("B 树的最小度数必须是大于等于 2 的整数")
        self.t = min_degree
        self.root = BNode()

    def _locate(self, key: int, path: list | None = None) -> bool:
        node = self.root
        while node.keys:
            index = bisect_left(node.keys, key)
            if path is not None:
                path.append(tuple(node.keys))
            if index < len(node.keys) and node.keys[index] == key:
                return True
            if not node.children:
                break
            node = node.children[index]
        return False

    def search(self, key: int) -> tuple[bool, tuple[tuple[int, ...], ...]]:
        path = []
        found = self._locate(key, path)
        return found, tuple(path)

    def insert(self, key: int, emit: Step = skip_step) -> bool:
        if self._locate(key):
            return False
        capacity = 2 * self.t - 1
        if len(self.root.keys) == capacity:
            self.root = BNode(children=[self.root])
            self._split(self.root, 0, emit)
        node = self.root
        while node.children:
            index = bisect_left(node.keys, key)
            if len(node.children[index].keys) == capacity:
                self._split(node, index, emit)
                if key > node.keys[index]:
                    index += 1
            node = node.children[index]
        node.keys.insert(bisect_left(node.keys, key), key)
        emit(f"将 {key} 插入叶节点", (key,))
        return True

    def _split(self, parent: BNode, index: int, emit: Step) -> None:
        child = parent.children[index]
        middle = self.t - 1
        promoted = child.keys[middle]
        sibling = BNode(child.keys[self.t:], child.children[self.t:])
        child.keys = child.keys[:middle]
        child.children = child.children[:self.t]
        parent.keys.insert(index, promoted)
        parent.children.insert(index + 1, sibling)
        emit(f"分裂满节点，将中间关键字 {promoted} 提升到父节点", (promoted,))

    def delete(self, key: int, emit: Step = skip_step) -> bool:
        if not self._locate(key):
            return False
        self._delete(self.root, key, emit)
        return True

    def _delete(self, node: BNode, key: int, emit: Step) -> None:
        index = bisect_left(node.keys, key)
        if index < len(node.keys) and node.keys[index] == key:
            if not node.children:
                node.keys.pop(index)
                emit(f"从叶节点移除 {key}", ())
                return

            left, right = node.children[index:index + 2]
            if len(left.keys) >= self.t:
                predecessor = self._extreme(left, maximum=True)
                self._delete(left, predecessor, emit)
                node.keys[index] = predecessor
                emit(f"用前驱 {predecessor} 替换内部关键字 {key}", (predecessor,))
            elif len(right.keys) >= self.t:
                successor = self._extreme(right, maximum=False)
                self._delete(right, successor, emit)
                node.keys[index] = successor
                emit(f"用后继 {successor} 替换内部关键字 {key}", (successor,))
            else:
                self._delete(self._merge(node, index, emit), key, emit)
            return

        child = node.children[index]
        if len(child.keys) < self.t:
            # 下探前先给子节点腾出一个可删除的关键字。
            if index > 0 and len(node.children[index - 1].keys) >= self.t:
                self._borrow(node, index, from_left=True, emit=emit)
            elif index + 1 < len(node.children) and len(node.children[index + 1].keys) >= self.t:
                self._borrow(node, index, from_left=False, emit=emit)
            elif index < len(node.keys):
                child = self._merge(node, index, emit)
            else:
                child = self._merge(node, index - 1, emit)
        self._delete(child, key, emit)

    @staticmethod
    def _extreme(node: BNode, maximum: bool) -> int:
        end = -1 if maximum else 0
        while node.children:
            node = node.children[end]
        return node.keys[end]

    def _borrow(self, parent: BNode, index: int, from_left: bool, emit: Step) -> None:
        child = parent.children[index]
        if from_left:
            sibling = parent.children[index - 1]
            demoted = parent.keys[index - 1]
            promoted = sibling.keys.pop()
            parent.keys[index - 1] = promoted
            child.keys.insert(0, demoted)
            if sibling.children:
                child.children.insert(0, sibling.children.pop())
        else:
            sibling = parent.children[index + 1]
            demoted = parent.keys[index]
            promoted = sibling.keys.pop(0)
            parent.keys[index] = promoted
            child.keys.append(demoted)
            if sibling.children:
                child.children.append(sibling.children.pop(0))
        side = "左" if from_left else "右"
        emit(f"向{side}兄弟借键，{promoted} 上移，{demoted} 下移", (promoted, demoted))

    def _merge(self, parent: BNode, index: int, emit: Step) -> BNode:
        left = parent.children[index]
        right = parent.children.pop(index + 1)
        separator = parent.keys.pop(index)
        left.keys.append(separator)
        left.keys.extend(right.keys)
        left.children.extend(right.children)
        if parent is self.root and not parent.keys:
            self.root = left
            emit(f"合并节点并下移 {separator}，树高减一", (separator,))
        else:
            emit(f"合并相邻节点，将分隔键 {separator} 下移", (separator,))
        return left

    def snapshot(self) -> ViewNode | None:
        def visit(node: BNode) -> ViewNode:
            return ViewNode(tuple(node.keys), tuple(visit(child) for child in node.children))

        return visit(self.root) if self.root.keys else None


@dataclass(frozen=True, slots=True)
class Frame:
    root: ViewNode | None
    message: str
    path: tuple[tuple[int, ...], ...] = ()
    visited: int = 0
    focus: tuple[int, ...] = ()


def create_frames(tree: BinarySearchTree | BTree, keys: list[int]) -> list[Frame]:
    frames = [Frame(None, "从空树开始")]

    def record(message: str, focus: tuple[int, ...]) -> None:
        frames.append(Frame(tree.snapshot(), message, focus=focus))

    stride = max(1, ceil(len(keys) / 24))
    for index, key in enumerate(keys, 1):
        if len(keys) <= 14:
            tree.insert(key, record)
        else:
            tree.insert(key)
            if index % stride == 0 or index == len(keys):
                record(f"已插入 {index} / {len(keys)} 个关键字", (key,))
    record(f"建树完成，录入 {len(keys)} 个不同的关键字", ())
    return frames


def action_frames(tree: BinarySearchTree | BTree, action: str, key: int) -> list[Frame]:
    found, path = tree.search(key)
    before = tree.snapshot()
    frames = [Frame(before, f"从根节点开始定位 {key}")]
    stride = max(1, ceil(len(path) / 42))
    for index, keys in enumerate(path, 1):
        if index % stride == 0 or index == len(path):
            label = "、".join(map(str, keys))
            frames.append(Frame(before, f"访问节点  [{label}]", path, index, keys))

    def record(message: str, focus: tuple[int, ...]) -> None:
        frames.append(Frame(tree.snapshot(), message, focus=focus))

    if action == "查找":
        outcome = "找到" if found else "未找到"
        focus = (key,) if found else ()
        detail = f"共访问 {len(path)} 个节点" if path else "当前是空树"
        frames.append(Frame(before, f"{outcome} {key}，{detail}", path, len(path), focus))
    elif action == "插入":
        if tree.insert(key, record):
            frames.append(Frame(frames[-1].root, f"已插入 {key}", focus=(key,)))
        else:
            frames.append(Frame(before, f"关键字 {key} 已存在", path, len(path), (key,)))
    elif tree.delete(key, record):
        frames.append(Frame(frames[-1].root, f"已删除 {key}", focus=frames[-1].focus))
    else:
        frames.append(Frame(before, f"找不到 {key}，无法删除", path, len(path)))
    return frames


BG = "#edf2f8"
PAPER = "#ffffff"
PLOT = "#f8fafd"
INK = "#132642"
MUTED = "#455e79"
BORDER = "#d3deec"
BLUE = "#1857b4"
PATH = "#2e74cc"
PATH_FILL = "#dcecff"
ORANGE = "#b85410"
FOCUS_FILL = "#fff0cb"
RED = "#b82844"
BLACK = "#19283f"
EDGE = "#8297b0"
SAMPLE = (40, 20, 60, 10, 30, 35, 70, 65, 80)

TREE_TYPES = (
    ("二叉搜索树", "BST", "左子树较小，右子树较大", BinarySearchTree),
    ("平衡二叉树", "AVL", "节点下方显示平衡因子", AVLTree),
    ("红黑树", "RB", "实线黑节点，虚线红节点", RedBlackTree),
    ("B 树", "B-TREE", "最小度数 t = 2，每个节点最多 3 个键", BTree),
)


@dataclass(slots=True)
class PlacedNode:
    x: float
    y: float
    widths: tuple[int, ...]

    @property
    def left(self) -> float:
        return self.x - sum(self.widths) / 2


def binary_layout(root: ViewNode, widths: Callable[[ViewNode], tuple[int, ...]]) -> dict:
    """用中序位置确定横坐标，让单侧子节点也保留清楚的左右关系。"""
    positions = {}
    stack = []
    node, depth = root, 0
    x = 0
    while stack or node is not None:
        while node is not None:
            stack.append((node, depth))
            node = node.children[0]
            depth += 1
        node, depth = stack.pop()
        sizes = widths(node)
        positions[node] = PlacedNode(x + sizes[0] / 2, depth * 56, sizes)
        x += sizes[0] + 15
        node = node.children[1]
        depth += 1
    return positions


def btree_layout(root: ViewNode, widths: Callable[[ViewNode], tuple[int, ...]]) -> dict:
    """先计算各子树占用的宽度，再把父节点放在子树组的上方。"""
    spans = {}
    cell_widths = {}
    spacing = 18

    def measure(node: ViewNode) -> float:
        cell_widths[node] = widths(node)
        children_span = sum(measure(child) for child in node.children)
        children_span += spacing * max(0, len(node.children) - 1)
        spans[node] = max(sum(cell_widths[node]), children_span)
        return spans[node]

    positions = {}

    def place(node: ViewNode, left: float, depth: int) -> None:
        center = left + spans[node] / 2
        positions[node] = PlacedNode(center, depth * 61, cell_widths[node])
        children_span = sum(spans[child] for child in node.children)
        children_span += spacing * max(0, len(node.children) - 1)
        child_left = center - children_span / 2
        for child in node.children:
            place(child, child_left, depth + 1)
            child_left += spans[child] + spacing

    measure(root)
    place(root, 0, 0)
    return positions


class TreePane(tk.Frame):
    def __init__(self, master: tk.Widget, name: str, code: str, description: str, fonts: dict) -> None:
        super().__init__(master, bg=PAPER, highlightbackground=BORDER, highlightthickness=1)
        self.fonts = fonts
        self.is_btree = code == "B-TREE"
        self.frame = Frame(None, "空树")
        self.render_job = None
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        heading = tk.Frame(self, bg=PAPER)
        heading.grid(row=0, column=0, columnspan=2, sticky="ew", padx=13, pady=(8, 7))
        tk.Label(heading, text=name, font=fonts["card"], bg=PAPER, fg=INK).pack(side="left")
        tk.Label(heading, text=code, font=fonts["small_bold"], bg=PAPER, fg=BLUE).pack(side="left", padx=8)
        tk.Label(heading, text=description, font=fonts["small"], bg=PAPER, fg=MUTED).pack(side="right")

        self.canvas = tk.Canvas(self, background=PLOT, highlightthickness=0, xscrollincrement=1, yscrollincrement=1)
        vertical = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        horizontal = ttk.Scrollbar(self, orient="horizontal", command=self.canvas.xview)
        self.canvas.configure(xscrollcommand=horizontal.set, yscrollcommand=vertical.set)
        self.canvas.grid(row=1, column=0, sticky="nsew", padx=(10, 0))
        vertical.grid(row=1, column=1, sticky="ns", padx=(0, 5))
        horizontal.grid(row=2, column=0, sticky="ew", padx=(10, 0))

        self.status = tk.Label(self, anchor="w", justify="left", font=fonts["small"], bg=PAPER, fg=INK)
        self.status.grid(row=3, column=0, columnspan=2, sticky="ew", padx=13, pady=(2, 6))
        self.canvas.bind("<Configure>", self._schedule_render)
        self.canvas.bind("<MouseWheel>", self._wheel)
        self.canvas.bind("<Shift-MouseWheel>", lambda event: self._wheel(event, horizontal=True))
        for button, units in ((4, -45), (5, 45)):
            self.canvas.bind(f"<Button-{button}>", lambda event, step=units: self.canvas.yview_scroll(step, "units"))
            self.canvas.bind(f"<Shift-Button-{button}>", lambda event, step=units: self.canvas.xview_scroll(step, "units"))

    def _wheel(self, event: tk.Event, horizontal: bool = False) -> str:
        scroll = self.canvas.xview_scroll if horizontal else self.canvas.yview_scroll
        amount = -event.delta if abs(event.delta) < 120 else -int(event.delta / 120 * 45)
        scroll(amount, "units")
        return "break"

    def _schedule_render(self, event: tk.Event | None = None) -> None:
        if self.render_job is None:
            self.render_job = self.after_idle(self._render)

    def show(self, frame: Frame) -> None:
        self.frame = frame
        self.status.configure(text=frame.message)
        self._schedule_render()

    def _node_widths(self, node: ViewNode) -> tuple[int, ...]:
        return tuple(max(35, self.fonts["key"].measure(str(key)) + 19) for key in node.keys)

    def _render(self) -> None:
        self.render_job = None
        canvas = self.canvas
        width = canvas.winfo_width()
        height = canvas.winfo_height()
        if width < 5 or height < 5:
            return
        canvas.delete("all")
        self.status.configure(wraplength=max(1, width - 16))
        root = self.frame.root
        if root is None:
            canvas.configure(scrollregion=(0, 0, width, height))
            canvas.create_text(width / 2, height / 2, text="空树", fill=MUTED, font=self.fonts["body"])
            return

        layout = btree_layout if self.is_btree else binary_layout
        points = layout(root, self._node_widths)
        content_width = max(point.x + sum(point.widths) / 2 for point in points.values())
        content_height = max(point.y for point in points.values())
        vertical_padding = 58 if root.balance is not None else 48
        if content_height:
            preferred_pitch = 61 if self.is_btree else 56
            min_scale = 43 / preferred_pitch
            vertical_scale = max(min_scale, min(1, (height - vertical_padding) / content_height))
        else:
            vertical_scale = 1
        content_height *= vertical_scale
        total_width = max(width, content_width + 34)
        total_height = max(height, content_height + vertical_padding)
        x_offset = (total_width - content_width) / 2
        y_offset = (total_height - content_height) / 2 - (5 if root.balance is not None else 0)
        for point in points.values():
            point.x += x_offset
            point.y = point.y * vertical_scale + y_offset
        canvas.configure(scrollregion=(0, 0, total_width, total_height))

        visited = set(self.frame.path[:self.frame.visited])
        focus = set(self.frame.focus)
        for node, point in points.items():
            self._draw_edges(node, point, points, visited)

        focused_point = None
        for node, point in points.items():
            active = focus.intersection(node.keys)
            on_path = node.keys in visited
            if active:
                focused_point = point
            if self.is_btree:
                self._draw_bnode(node, point, on_path, active)
            else:
                self._draw_binary(node, point, on_path, bool(active))

        if focused_point is not None:
            self._reveal(focused_point, width, height, total_width, total_height)

    def _draw_edges(self, node: ViewNode, point: PlacedNode, points: dict, visited: set) -> None:
        x = point.left
        for index, child in enumerate(node.children):
            if self.is_btree and index:
                x += point.widths[index - 1]
            if child is None:
                continue
            end = points[child]
            on_path = node.keys in visited and child.keys in visited
            start_x = x if self.is_btree else point.x
            self.canvas.create_line(
                start_x, point.y + 15, end.x, end.y - 16,
                fill=PATH if on_path else EDGE, width=2.6 if on_path else 1.3,
            )

    def _draw_binary(self, node: ViewNode, point: PlacedNode, on_path: bool, active: bool) -> None:
        canvas = self.canvas
        x, y = point.x, point.y
        half = point.widths[0] / 2
        if active or on_path:
            canvas.create_oval(x - half - 4, y - 19, x + half + 4, y + 19,
                               outline=ORANGE if active else PATH, width=2)
        if node.red is None:
            fill = FOCUS_FILL if active else PATH_FILL if on_path else PAPER
            fg, outline = INK, "#7892af"
        else:
            fill = RED if node.red else BLACK
            fg, outline = PAPER, fill
        canvas.create_oval(x - half, y - 15, x + half, y + 15, fill=fill, outline=outline, width=1)
        if node.red:
            canvas.create_oval(x - half + 2, y - 13, x + half - 2, y + 13,
                               outline="#ffd4dd", dash=(2, 2))
        canvas.create_text(x, y, text=str(node.keys[0]), fill=fg, font=self.fonts["key"])
        if node.balance is not None:
            color = RED if abs(node.balance) > 1 else MUTED
            label = f"{node.balance:+d}" if node.balance else "0"
            canvas.create_text(x, y + 24, text=label, fill=color, font=self.fonts["balance"])

    def _draw_bnode(self, node: ViewNode, point: PlacedNode, on_path: bool, active: set) -> None:
        x, y = point.left, point.y
        for key, cell in zip(node.keys, point.widths):
            fill = FOCUS_FILL if key in active else PATH_FILL if on_path else PAPER
            self.canvas.create_rectangle(x, y - 15, x + cell, y + 15, fill=fill,
                                         outline=PATH if on_path else "#7892af")
            if key in active:
                self.canvas.create_rectangle(x + 1, y - 14, x + cell - 1, y + 14, outline=ORANGE, width=2)
            self.canvas.create_text(x + cell / 2, y, text=str(key), fill=INK, font=self.fonts["key"])
            x += cell

    def _reveal(self, point: PlacedNode, width: int, height: int, total_width: float, total_height: float) -> None:
        canvas = self.canvas
        if total_width > width:
            visible_left = canvas.canvasx(0)
            if point.left < visible_left + 10 or point.x * 2 - point.left > visible_left + width - 10:
                canvas.xview_moveto(max(0, (point.x - width / 2) / total_width))
        if total_height > height:
            visible_top = canvas.canvasy(0)
            if not visible_top + 20 <= point.y <= visible_top + height - 25:
                canvas.yview_moveto(max(0, (point.y - height / 2) / total_height))


def parse_keys(raw: str) -> list[int]:
    values = [part for part in re.split(r"[\s,，]+", raw.strip()) if part]
    if any(re.fullmatch(r"[+-]?\d+", part) is None for part in values):
        raise ValueError("请输入整数，多个整数可用空格或逗号分隔")
    return [int(part) for part in values]


class TreeVisualizer:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        root.title("树结构可视化")
        root.configure(bg=BG)
        width = min(1240, root.winfo_screenwidth() - 60)
        height = min(850, root.winfo_screenheight() - 90)
        root.geometry(f"{width}x{height}")
        root.minsize(min(810, width), min(620, height))
        root.columnconfigure(0, weight=1)
        root.rowconfigure(3, weight=1)

        families = set(font.families(root))
        family = next((name for name in ("Microsoft YaHei UI", "PingFang SC", "Noto Sans CJK SC")
                       if name in families), font.nametofont("TkDefaultFont").actual("family"))
        self.fonts = {
            "title": font.Font(root, family=family, size=21, weight="bold"),
            "card": font.Font(root, family=family, size=11, weight="bold"),
            "body": font.Font(root, family=family, size=10),
            "small": font.Font(root, family=family, size=9),
            "small_bold": font.Font(root, family=family, size=9, weight="bold"),
            "key": font.Font(root, family=font.nametofont("TkFixedFont").actual("family"), size=10, weight="bold"),
            "balance": font.Font(root, family=family, size=8),
        }
        style = ttk.Style(root)
        style.configure("Tree.TEntry", padding=(9, 6), font=self.fonts["body"])

        self.sequence = tk.StringVar(value=" ".join(map(str, SAMPLE)))
        self.key = tk.StringVar(value="35")
        self.trees = []
        self.keys = set()
        self.frames = []
        self.panes = []
        self.tabs = []
        self.selected = 0
        self.index = 0
        self.play_job = None

        self._build_header()
        self._build_inputs()
        self._build_switcher()
        self._build_panels()
        self._build_playback()
        self._load_sequence(list(SAMPLE), animate=False)
        self.select(0)

    def _button(self, parent: tk.Widget, label: str, command: Callable, primary: bool = False) -> tk.Button:
        bg, fg = (BLUE, PAPER) if primary else ("#e5edf8", INK)
        button = tk.Button(
            parent, text=label, command=command, font=self.fonts["small_bold"],
            bg=bg, fg=fg, activebackground="#164a96" if primary else "#d4e2f4", activeforeground=fg,
            disabledforeground="#697c95", relief="flat", borderwidth=0, padx=12, pady=5,
            highlightthickness=1, highlightbackground=bg, highlightcolor=ORANGE, takefocus=True, cursor="hand2",
        )
        return button

    def _build_header(self) -> None:
        header = tk.Frame(self.root, bg=BLACK, padx=22, pady=12)
        header.grid(row=0, column=0, sticky="ew")
        title = tk.Frame(header, bg=BLACK)
        title.pack(side="left")
        tk.Label(title, text="树结构可视化", font=self.fonts["title"], fg=PAPER, bg=BLACK).pack(anchor="w")
        tk.Label(title, text="对同一组整数执行操作，比较四种树的结构变化。",
                 font=self.fonts["small"], bg=BLACK, fg="#d1def0").pack(anchor="w", pady=(2, 0))
        self.count_label = tk.Label(header, font=self.fonts["body"], bg=BLACK, fg=PAPER)
        self.count_label.pack(side="right", padx=2)

    def _build_inputs(self) -> None:
        toolbar = tk.Frame(self.root, bg=PAPER, padx=12, pady=8, highlightthickness=1, highlightbackground=BORDER)
        toolbar.grid(row=1, column=0, sticky="ew", padx=16, pady=(12, 4))
        toolbar.columnconfigure(0, weight=1)

        tk.Label(toolbar, text="建树序列（逗号或空格分隔）", font=self.fonts["small_bold"],
                 fg=INK, bg=PAPER).grid(row=0, column=0, sticky="w")
        sequence_entry = ttk.Entry(toolbar, textvariable=self.sequence, style="Tree.TEntry", font=self.fonts["body"])
        sequence_entry.grid(row=1, column=0, sticky="ew", pady=(2, 0))
        sequence_entry.bind("<Return>", lambda event: self.create())
        self._button(toolbar, "创建", self.create, primary=True).grid(row=1, column=1, padx=(8, 4))
        self._button(toolbar, "示例", self.load_sample).grid(row=1, column=2)

        ttk.Separator(toolbar, orient="vertical").grid(row=0, column=3, rowspan=2, sticky="ns", padx=14)
        tk.Label(toolbar, text="操作关键字", font=self.fonts["small_bold"], fg=INK, bg=PAPER).grid(row=0, column=4, sticky="w")
        key_entry = ttk.Entry(toolbar, textvariable=self.key, width=12, style="Tree.TEntry", font=self.fonts["body"])
        key_entry.grid(row=1, column=4, sticky="ew", pady=(2, 0))
        key_entry.bind("<Return>", lambda event: self.run_action("查找"))
        for column, action in enumerate(("插入", "删除", "查找"), 5):
            button = self._button(toolbar, action, lambda name=action: self.run_action(name), primary=action == "查找")
            button.grid(row=1, column=column, padx=(5, 0))

    def _build_switcher(self) -> None:
        row = tk.Frame(self.root, bg=BG)
        row.grid(row=2, column=0, sticky="ew", padx=16, pady=(4, 7))
        labels = ("四树对照", *(code if code != "B-TREE" else "B 树" for _, code, _, _ in TREE_TYPES))
        for index, label in enumerate(labels):
            button = self._button(row, label, lambda i=index: self.select(i))
            button.pack(side="left", padx=(0, 5))
            self.tabs.append(button)
        tk.Label(row, text="橙框 · 当前关键字", font=self.fonts["small_bold"], bg=BG, fg=ORANGE).pack(side="right", padx=(12, 2))
        tk.Label(row, text="蓝线 · 查找路径", font=self.fonts["small_bold"], bg=BG, fg=BLUE).pack(side="right")

    def _build_panels(self) -> None:
        self.panel_grid = tk.Frame(self.root, bg=BG)
        self.panel_grid.grid(row=3, column=0, sticky="nsew", padx=16)
        for name, code, description, _ in TREE_TYPES:
            self.panes.append(TreePane(self.panel_grid, name, code, description, self.fonts))

    def _build_playback(self) -> None:
        footer = tk.Frame(self.root, bg=BG)
        footer.grid(row=4, column=0, sticky="ew", padx=16, pady=(7, 9))
        self.previous_button = self._button(footer, "上一步", lambda: self.move(-1))
        self.play_button = self._button(footer, "播放", self.toggle_play, primary=True)
        self.next_button = self._button(footer, "下一步", lambda: self.move(1))
        for button in (self.previous_button, self.play_button, self.next_button):
            button.pack(side="left", padx=(0, 5))
        self.progress = tk.Label(footer, width=11, anchor="w", font=self.fonts["small_bold"], fg=BLUE, bg=BG)
        self.progress.pack(side="left", padx=(4, 10))
        self.operation = tk.Label(footer, anchor="w", font=self.fonts["body"], fg=INK, bg=BG)
        self.operation.pack(side="left", fill="x", expand=True)

    def select(self, selection: int) -> None:
        self.pause()
        self.selected = selection
        for index, button in enumerate(self.tabs):
            bg, fg = (BLUE, PAPER) if index == selection else ("#e5edf8", INK)
            button.configure(bg=bg, fg=fg, highlightbackground=bg)
        for pane in self.panes:
            pane.grid_forget()
        for index in range(2):
            weight = 1 if index == 0 or selection == 0 else 0
            self.panel_grid.columnconfigure(index, weight=weight, uniform="panel")
            self.panel_grid.rowconfigure(index, weight=weight, uniform="panel")
        if selection:
            self.panes[selection - 1].grid(row=0, column=0, sticky="nsew")
        else:
            for index, pane in enumerate(self.panes):
                row, col = divmod(index, 2)
                pane.grid(row=row, column=col, sticky="nsew", padx=(4 if col else 0, 0 if col else 4),
                          pady=(4 if row else 0, 0 if row else 4))
        self.index = min(self.index, self._length() - 1)
        self._show_frame()

    def _length(self) -> int:
        if self.selected:
            return len(self.frames[self.selected - 1])
        return max(map(len, self.frames))

    def _show_frame(self) -> None:
        for pane, frames in zip(self.panes, self.frames):
            pane.show(frames[min(self.index, len(frames) - 1)])
        end = self._length() - 1
        self.progress.configure(text=f"{self.index + 1} / {end + 1} 步")
        self.previous_button.configure(state="normal" if self.index else "disabled")
        self.next_button.configure(state="normal" if self.index < end else "disabled")
        label = "暂停" if self.play_job is not None else "重播" if self.index == end and end else "播放"
        self.play_button.configure(text=label, state="normal" if end else "disabled")

    def _start(self, message: str, animate: bool) -> None:
        self.operation.configure(text=message, fg=INK)
        self.count_label.configure(text=f"{len(self.keys)} 个关键字")
        self.index = 0
        if animate and self._length() > 1:
            self.play_job = self.root.after(300, self._tick)
        self._show_frame()

    def pause(self) -> None:
        if self.play_job is not None:
            self.root.after_cancel(self.play_job)
            self.play_job = None

    def _tick(self) -> None:
        self.play_job = None
        self.index += 1
        length = self._length()
        if self.index < length - 1:
            delay = max(200, min(480, 4200 // length))
            self.play_job = self.root.after(delay, self._tick)
        self._show_frame()

    def move(self, offset: int) -> None:
        self.pause()
        self.index = min(max(0, self.index + offset), self._length() - 1)
        self._show_frame()

    def toggle_play(self) -> None:
        if self.play_job is not None:
            self.pause()
        elif self._length() > 1:
            if self.index == self._length() - 1:
                self.index = 0
            self.play_job = self.root.after(300, self._tick)
        self._show_frame()

    def _load_sequence(self, values: list[int], animate: bool = True) -> None:
        self.pause()
        ordered_keys = list(dict.fromkeys(values))
        self.keys = set(ordered_keys)
        self.trees = [factory() for _, _, _, factory in TREE_TYPES]
        if animate:
            self.frames = [create_frames(tree, ordered_keys) for tree in self.trees]
            message = "创建空树" if not self.keys else "按输入顺序创建四棵树"
            if len(values) != len(ordered_keys):
                message += f"，已跳过 {len(values) - len(ordered_keys)} 个重复值"
        else:
            for tree in self.trees:
                for key in ordered_keys:
                    tree.insert(key)
            self.frames = [[Frame(tree.snapshot(), "示例已加载")] for tree in self.trees]
            message = "可输入关键字并执行插入、删除或查找。"
        self._start(message, animate)

    def load_sample(self) -> None:
        self.sequence.set(" ".join(map(str, SAMPLE)))
        self._load_sequence(list(SAMPLE))

    def create(self) -> None:
        try:
            values = parse_keys(self.sequence.get())
        except ValueError:
            self.operation.configure(text="建树序列须填写整数，多个整数用空格或逗号分隔。", fg=RED)
            return
        self._load_sequence(values)

    def run_action(self, action: str) -> None:
        try:
            values = parse_keys(self.key.get())
            if len(values) != 1:
                raise ValueError
        except ValueError:
            self.operation.configure(text="操作关键字须填写一个整数。", fg=RED)
            return
        self.pause()
        key = values[0]
        self.frames = [action_frames(tree, action, key) for tree in self.trees]
        if action == "插入":
            self.keys.add(key)
        elif action == "删除":
            self.keys.discard(key)
        self._start(f"{action}  {key}", animate=True)


def main() -> None:
    root = tk.Tk()
    TreeVisualizer(root)
    root.mainloop()


if __name__ == "__main__":
    main()
