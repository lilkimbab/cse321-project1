import csv

# B-tree implementation
class BTreeNode:
    # key: student ID, rid: record ID
    def __init__(self, is_leaf):
        self.is_leaf = is_leaf
        self.keys = []
        self.rids = []
        self.children = []

class BTreeIndex:
    def __init__(self, order):
        self.order = order
        self.max_keys = order - 1
        self.min_keys = (order + 1) // 2 - 1
        self.root = BTreeNode(True)
        self.split_count = 0

    def search(self, key):
        node = self.root
        while True:
            i = 0
            while i < len(node.keys) and key > node.keys[i]:
                i += 1
            if i < len(node.keys) and key == node.keys[i]:
                return node.rids[i]
            if node.is_leaf:
                return None
            node = node.children[i]

    def range_query(self, start_key, end_key):
        result = []
        self.range_node(self.root, start_key, end_key, result)
        return result

    def range_node(self, node, start_key, end_key, result):
        i = 0
        while i < len(node.keys) and node.keys[i] < start_key:
            i += 1
        if not node.is_leaf:
            self.range_node(node.children[i], start_key, end_key, result)
        while i < len(node.keys) and node.keys[i] <= end_key:
            result.append(node.rids[i])
            if not node.is_leaf:
                self.range_node(node.children[i + 1], start_key, end_key, result)
            i += 1

    # Insert into a leaf first, then propagate splits upward if needed.
    def insert(self, key, rid):
        path = []
        node = self.root
        while not node.is_leaf:
            i = 0
            while i < len(node.keys) and key > node.keys[i]:
                i += 1
            if i < len(node.keys) and key == node.keys[i]:
                node.rids[i] = rid
                return
            path.append((node, i))
            node = node.children[i]
        i = 0
        while i < len(node.keys) and key > node.keys[i]:
            i += 1
        if i < len(node.keys) and key == node.keys[i]:
            node.rids[i] = rid
            return
        node.keys.insert(i, key)
        node.rids.insert(i, rid)
        while len(node.keys) > self.max_keys:
            if len(path) == 0:
                self.split_root()
                break
            parent, child_idx = path.pop()
            self.split_child(parent, child_idx)
            node = parent

    # Root split creates a new root and promotes the median key.
    def split_root(self):
        self.split_count += 1
        old_root = self.root
        mid = len(old_root.keys) // 2
        new_root = BTreeNode(False)
        left = BTreeNode(old_root.is_leaf)
        right = BTreeNode(old_root.is_leaf)
        left.keys = old_root.keys[:mid]
        left.rids = old_root.rids[:mid]
        new_root.keys = [old_root.keys[mid]]
        new_root.rids = [old_root.rids[mid]]
        right.keys = old_root.keys[mid + 1:]
        right.rids = old_root.rids[mid + 1:]
        if not old_root.is_leaf:
            left.children = old_root.children[:mid + 1]
            right.children = old_root.children[mid + 1:]
        new_root.children = [left, right]
        self.root = new_root
    
    # Split an overflowing child and move its median key into the parent.
    def split_child(self, parent, index):
        self.split_count += 1
        child = parent.children[index]
        mid = len(child.keys) // 2
        new_child = BTreeNode(child.is_leaf)
        new_child.keys = child.keys[mid + 1:]
        new_child.rids = child.rids[mid + 1:]
        if not child.is_leaf:
            new_child.children = child.children[mid + 1:]
            child.children = child.children[:mid + 1]
        parent.keys.insert(index, child.keys[mid])
        parent.rids.insert(index, child.rids[mid])
        parent.children.insert(index + 1, new_child)
        child.keys = child.keys[:mid]
        child.rids = child.rids[:mid]

    def node_count(self):
        count = 0
        stack = [self.root]
        while stack:
            node = stack.pop()
            count += 1
            for child in node.children:
                stack.append(child)
        return count

    def key_count(self):
        count = 0
        stack = [self.root]
        while stack:
            node = stack.pop()
            count += len(node.keys)
            for child in node.children:
                stack.append(child)
        return count

    # Delete uses predecessor replacement when the key is found in an internal node.
    def delete(self, key):
        node = self.root
        path = []
        while True:
            i = 0
            while i < len(node.keys) and key > node.keys[i]:
                i += 1
            if i < len(node.keys) and key == node.keys[i]:
                if node.is_leaf:
                    node.keys.pop(i)
                    node.rids.pop(i)
                    self.fix_upward(path)
                    return True
                else:
                    pred_path = path.copy()
                    pred_path.append((node, i))
                    pred_node = node.children[i]
                    while not pred_node.is_leaf:
                        pred_index = len(pred_node.children) - 1
                        pred_path.append((pred_node, pred_index))
                        pred_node = pred_node.children[pred_index]
                    pred_idx = len(pred_node.keys) - 1
                    node.keys[i] = pred_node.keys[pred_idx]
                    node.rids[i] = pred_node.rids[pred_idx]
                    pred_node.keys.pop(pred_idx)
                    pred_node.rids.pop(pred_idx)
                    self.fix_upward(pred_path)
                    return True
            if node.is_leaf:
                return False
            path.append((node, i))
            node = node.children[i]
    
    # Repair underflow by borrowing from a sibling first, then merging if needed.
    def fix_underflow(self, parent, index):
        child = parent.children[index]
        if len(child.keys) >= self.min_keys:
            return
        left = None
        right = None
        if index > 0:
            left = parent.children[index - 1]
        if index + 1 < len(parent.children):
            right = parent.children[index + 1]
        if left is not None and len(left.keys) > self.min_keys:
            child.keys.insert(0, parent.keys[index - 1])
            child.rids.insert(0, parent.rids[index - 1])
            parent.keys[index - 1] = left.keys.pop()
            parent.rids[index - 1] = left.rids.pop()
            if not left.is_leaf:
                child.children.insert(0, left.children.pop())
            return
        if right is not None and len(right.keys) > self.min_keys:
            child.keys.append(parent.keys[index])
            child.rids.append(parent.rids[index])
            parent.keys[index] = right.keys.pop(0)
            parent.rids[index] = right.rids.pop(0)
            if not right.is_leaf:
                child.children.append(right.children.pop(0))
            return
        if left is not None:
            left.keys.append(parent.keys.pop(index - 1))
            left.rids.append(parent.rids.pop(index - 1))
            left.keys.extend(child.keys)
            left.rids.extend(child.rids)
            left.children.extend(child.children)
            parent.children.pop(index)
            return
        if right is not None:
            child.keys.append(parent.keys.pop(index))
            child.rids.append(parent.rids.pop(index))
            child.keys.extend(right.keys)
            child.rids.extend(right.rids)
            child.children.extend(right.children)
            parent.children.pop(index + 1)
            return
    
    def fix_upward(self, path):
        while len(path) > 0:
            parent, index = path.pop()
            self.fix_underflow(parent, index)
            if parent == self.root:
                break
            if len(parent.keys) >= self.min_keys:
                break
        if not self.root.is_leaf and len(self.root.keys) == 0:
            self.root = self.root.children[0]

    def utilization(self):
        total_slots = self.node_count() * self.max_keys
        if total_slots == 0:
            return 0
        return self.key_count() / total_slots

    def validate(self):
        leaf_lvls = []
        def check_node(node, depth, is_root, low, high):
            if len(node.keys) != len(node.rids):
                return False 
            if len(node.keys) > self.max_keys:
                return False
            if not is_root and len(node.keys) < self.min_keys:
                return False
            for i in range(1, len(node.keys)):
                if node.keys[i - 1] >= node.keys[i]:
                    return False
            for key in node.keys:
                if low is not None and key <= low:
                    return False
                if high is not None and key >= high:
                    return False
            if node.is_leaf:
                if len(node.children) != 0:
                    return False
                leaf_lvls.append(depth)
                return True
            if len(node.children) != len(node.keys) + 1:
                return False
            for i in range(len(node.children)):
                child_low = low if i == 0 else node.keys[i - 1]
                child_high = high if i == len(node.keys) else node.keys[i]
                if not check_node(node.children[i], depth + 1, False, child_low, child_high):
                    return False
            return True
        if not check_node(self.root, 0, True, None, None):
            return False
        return len(set(leaf_lvls)) == 1

 
# B*-tree reuses B-tree search/delete but changes insertion overflow handling.
class BStarTreeIndex(BTreeIndex):
    def insert(self, key, rid):
        path = []
        node = self.root
        while not node.is_leaf:
            i = 0
            while i < len(node.keys) and key > node.keys[i]:
                i += 1
            if i < len(node.keys) and key == node.keys[i]:
                node.rids[i] = rid
                return
            path.append((node, i))
            node = node.children[i]
        i = 0
        while i < len(node.keys) and key > node.keys[i]:
            i += 1
        if i < len(node.keys) and key == node.keys[i]:
            node.rids[i] = rid
            return
        node.keys.insert(i, key)
        node.rids.insert(i, rid)
        while len(node.keys) > self.max_keys:
            if len(path) == 0:
                self.split_root()
                break
            parent, index = path.pop()
            if self.try_redist(parent, index):
                break
            self.split_2_to_3(parent, index)
            node = parent
    
    # Try to use free space in a sibling before splitting the node.
    def try_redist(self, parent, index):
        if index > 0:
            left = parent.children[index - 1]
            if len(left.keys) < self.max_keys:
                self.redist_left(parent, index)
                return True
        if index + 1 < len(parent.children):
            right = parent.children[index + 1]
            if len(right.keys) < self.max_keys:
                self.redist_right(parent, index)
                return True
        return False
    
    def redist_left(self, parent, index):
        left = parent.children[index - 1]
        child = parent.children[index]
        keys = left.keys + [parent.keys[index - 1]] + child.keys
        rids = left.rids + [parent.rids[index - 1]] + child.rids
        split_idx = len(keys) // 2
        left.keys = keys[:split_idx]
        left.rids = rids[:split_idx]
        parent.keys[index - 1] = keys[split_idx]
        parent.rids[index - 1] = rids[split_idx]
        child.keys = keys[split_idx + 1:]
        child.rids = rids[split_idx + 1:]
        if not child.is_leaf:
            children = left.children + child.children
            left.children = children[:len(left.keys) + 1]
            child.children = children[len(left.keys) + 1:]
    
    def redist_right(self, parent, index):
        child = parent.children[index]
        right = parent.children[index + 1]
        keys = child.keys + [parent.keys[index]] + right.keys
        rids = child.rids + [parent.rids[index]] + right.rids
        split_idx = len(keys) // 2
        child.keys = keys[:split_idx]
        child.rids = rids[:split_idx]
        parent.keys[index] = keys[split_idx]
        parent.rids[index] = rids[split_idx]
        right.keys = keys[split_idx + 1:]
        right.rids = rids[split_idx + 1:]
        if not child.is_leaf:
            children = child.children + right.children
            child.children = children[:len(child.keys) + 1]
            right.children = children[len(child.keys) + 1:]
    
    # When redistribution is impossible, split two full nodes into three nodes.
    def split_2_to_3(self, parent, index):
        if index > 0:
            left_idx = index - 1
            first = parent.children[left_idx]
            second = parent.children[index]
            sep_idx = left_idx
        else:
            first = parent.children[index]
            second = parent.children[index + 1]
            sep_idx = index
        keys = first.keys + [parent.keys[sep_idx]] + second.keys
        rids = first.rids + [parent.rids[sep_idx]] + second.rids
        left_count = len(keys) // 3
        sep1 = left_count
        mid_count = (len(keys) - left_count - 1) // 2
        sep2 = left_count + 1 + mid_count
        middle = BTreeNode(first.is_leaf)
        first.keys = keys[:sep1]
        first.rids = rids[:sep1]
        parent.keys[sep_idx] = keys[sep1]
        parent.rids[sep_idx] = rids[sep1]
        middle.keys = keys[sep1 + 1:sep2]
        middle.rids = rids[sep1 + 1:sep2]
        parent.keys.insert(sep_idx + 1, keys[sep2])
        parent.rids.insert(sep_idx + 1, rids[sep2])
        second.keys = keys[sep2 + 1:]
        second.rids = rids[sep2 + 1:]
        if not first.is_leaf:
            children = first.children + second.children
            first.children = children[:len(first.keys) + 1]
            mid_start = len(first.keys) + 1
            mid_end = mid_start + len(middle.keys) + 1
            middle.children = children[mid_start:mid_end]
            second.children = children[mid_end:]
        parent.children.insert(sep_idx + 1, middle)
        self.split_count += 1


# B+-tree stores all RIDs in leaves and uses internal keys only as separators.
class BPlusTreeNode:
    def __init__(self, is_leaf):
        self.is_leaf = is_leaf
        self.keys = []
        self.children = []
        self.rids = []
        self.next = None

class BPlusTreeIndex:
    def __init__(self, order):
        self.order = order
        self.max_keys = order - 1
        self.min_internal = (order + 1) // 2 - 1
        self.min_leaf = order // 2
        self.root = BPlusTreeNode(True)
        self.first_leaf = self.root
        self.split_count = 0

    def search(self, key):
        node = self.root
        while not node.is_leaf:
            i = 0
            while i < len(node.keys) and key >= node.keys[i]:
                i += 1
            node = node.children[i]
        i = 0
        while i < len(node.keys):
            if node.keys[i] == key:
                return node.rids[i]
            i += 1
        return None
    
    def node_count(self):
        count = 0
        stack = [self.root]
        while stack:
            node = stack.pop()
            count += 1
            for child in node.children:
                stack.append(child)
        return count

    def key_count(self):
        count = 0
        stack = [self.root]
        while stack:
            node = stack.pop()
            count += len(node.keys)
            for child in node.children:
                stack.append(child)
        return count

    def insert(self, key, rid):
        path = []
        node = self.root
        while not node.is_leaf:
            i = 0
            while i < len(node.keys) and key >= node.keys[i]:
                i += 1
            path.append((node, i))
            node = node.children[i]
        i = 0
        while i < len(node.keys) and key > node.keys[i]:
            i += 1
        if i < len(node.keys) and key == node.keys[i]:
            node.rids[i] = rid
            return
        node.keys.insert(i, key)
        node.rids.insert(i, rid)
        if len(node.keys) > self.max_keys:
            if len(path) == 0:
                self.split_root()
            else:
                parent, index = path.pop()
                self.split_leaf_child(parent, index)
                while len(parent.keys) > self.max_keys:
                    if len(path) == 0:
                        self.split_root()
                        break
                    gparent, parent_idx = path.pop()
                    self.split_internal_child(gparent, parent_idx)
                    parent = gparent
    
    def split_root(self):
        if self.root.is_leaf:
            self.split_leaf_root()
        else:
            self.split_internal_root()

    # Leaf splits keep all data entries in leaves and copy the first right key upward.
    def split_leaf_root(self):
        old_root = self.root
        mid = (len(old_root.keys) + 1) // 2
        left = BPlusTreeNode(True)
        right = BPlusTreeNode(True)
        left.keys = old_root.keys[:mid]
        left.rids = old_root.rids[:mid]
        right.keys = old_root.keys[mid:]
        right.rids = old_root.rids[mid:]
        left.next = right
        new_root = BPlusTreeNode(False)
        new_root.keys = [right.keys[0]]
        new_root.children = [left, right]
        self.root = new_root
        self.first_leaf = left
        self.split_count += 1

    def split_leaf_child(self, parent, index):
        leaf = parent.children[index]
        mid = (len(leaf.keys) + 1) // 2
        new_leaf = BPlusTreeNode(True)
        new_leaf.keys = leaf.keys[mid:]
        new_leaf.rids = leaf.rids[mid:]
        leaf.keys = leaf.keys[:mid]
        leaf.rids = leaf.rids[:mid]
        new_leaf.next = leaf.next
        leaf.next = new_leaf
        parent.keys.insert(index, new_leaf.keys[0])
        parent.children.insert(index + 1, new_leaf)
        self.split_count += 1

    def split_internal_root(self):
        old_root = self.root
        mid = len(old_root.keys) // 2
        left = BPlusTreeNode(False)
        right = BPlusTreeNode(False)
        left.keys = old_root.keys[:mid]
        left.children = old_root.children[:mid + 1]
        right.keys = old_root.keys[mid + 1:]
        right.children = old_root.children[mid + 1:]
        new_root = BPlusTreeNode(False)
        new_root.keys = [old_root.keys[mid]]
        new_root.children = [left, right]
        self.root = new_root
        self.split_count += 1
    
    def split_internal_child(self, parent, index):
        child = parent.children[index]
        mid = len(child.keys) // 2
        new_child = BPlusTreeNode(False)
        new_child.keys = child.keys[mid + 1:]
        new_child.children = child.children[mid + 1:]
        up_key = child.keys[mid]
        child.keys = child.keys[:mid]
        child.children = child.children[:mid + 1]
        parent.keys.insert(index, up_key)
        parent.children.insert(index + 1, new_child)
        self.split_count += 1

    # After deleting from a leaf, separators and leaf links may need repair.
    def delete(self, key):
        node = self.root
        path = []
        while not node.is_leaf:
            i = 0
            while i < len(node.keys) and key >= node.keys[i]:
                i += 1
            path.append((node, i))
            node = node.children[i]
        i = 0
        while i < len(node.keys) and node.keys[i] < key:
            i += 1
        if i == len(node.keys) or node.keys[i] != key:
            return False
        old_path = path.copy()
        node.keys.pop(i)
        node.rids.pop(i)
        self.fix_leaf(path)
        self.refresh_path(old_path)
        self.refresh_first()
        return True

    def shrink_root(self):
        if not self.root.is_leaf and len(self.root.keys) == 0:
            self.root = self.root.children[0]

    def refresh_first(self):
        node = self.root
        while not node.is_leaf:
            node = node.children[0]
        self.first_leaf = node

    def min_key(self, node):
        while not node.is_leaf:
            node = node.children[0]
        if len(node.keys) == 0:
            return None
        return node.keys[0]

    # Keep each separator equal to the minimum key of its right child.
    def refresh_keys(self, node):
        if node.is_leaf:
            return
        for child in node.children:
            self.refresh_keys(child)
        for i in range(len(node.keys)):
            min_key = self.min_key(node.children[i + 1])
            if min_key is not None:
                node.keys[i] = min_key

    def refresh_path(self, path):
        for parent, _ in reversed(path):
            if parent.is_leaf:
                continue
            for i in range(len(parent.keys)):
                min_key = self.min_key(parent.children[i + 1])
                if min_key is not None:
                    parent.keys[i] = min_key

    # Fix leaf underflow by merging first, then redistributing if merge is not possible.
    def fix_leaf(self, path):
        if len(path) == 0:
            self.shrink_root()
            return
        parent, index = path.pop()
        leaf = parent.children[index]
        if len(leaf.keys) >= self.min_leaf:
            return
        left = None
        right = None
        if index > 0:
            left = parent.children[index - 1]
        if index + 1 < len(parent.children):
            right = parent.children[index + 1]
        if left is not None and len(left.keys) + len(leaf.keys) <= self.max_keys:
            left.keys.extend(leaf.keys)
            left.rids.extend(leaf.rids)
            left.next = leaf.next
            parent.keys.pop(index - 1)
            parent.children.pop(index)
            self.fix_internal(path)
            self.shrink_root()
            return
        if right is not None and len(leaf.keys) + len(right.keys) <= self.max_keys:
            leaf.keys.extend(right.keys)
            leaf.rids.extend(right.rids)
            leaf.next = right.next
            parent.keys.pop(index)
            parent.children.pop(index + 1)
            self.fix_internal(path)
            self.shrink_root()
            return
        if left is not None and len(left.keys) > self.min_leaf:
            leaf.keys.insert(0, left.keys.pop())
            leaf.rids.insert(0, left.rids.pop())
            parent.keys[index - 1] = leaf.keys[0]
            return
        if right is not None and len(right.keys) > self.min_leaf:
            leaf.keys.append(right.keys.pop(0))
            leaf.rids.append(right.rids.pop(0))
            parent.keys[index] = right.keys[0]
            return

    def fix_internal(self, path):
        while len(path) > 0:
            parent, index = path.pop()
            child = parent.children[index]
            if len(child.keys) >= self.min_internal:
                break
            left = None
            right = None
            if index > 0:
                left = parent.children[index - 1]
            if index + 1 < len(parent.children):
                right = parent.children[index + 1]
            if left is not None and len(left.keys) > self.min_internal:
                child.keys.insert(0, parent.keys[index - 1])
                child.children.insert(0, left.children.pop())
                parent.keys[index - 1] = left.keys.pop()
            elif right is not None and len(right.keys) > self.min_internal:
                child.keys.append(parent.keys[index])
                child.children.append(right.children.pop(0))
                parent.keys[index] = right.keys.pop(0)
            elif left is not None:
                left.keys.append(parent.keys.pop(index - 1))
                left.keys.extend(child.keys)
                left.children.extend(child.children)
                parent.children.pop(index)
            elif right is not None:
                child.keys.append(parent.keys.pop(index))
                child.keys.extend(right.keys)
                child.children.extend(right.children)
                parent.children.pop(index + 1)
            else:
                break
            for node in [left, child, right, parent]:
                if node is not None and not node.is_leaf:
                    self.refresh_keys(node)
            if parent == self.root:
                break
            if len(parent.keys) >= self.min_internal:
                break
        self.shrink_root()

    # Range scan starts at the first matching leaf and follows linked leaves.
    def range_query(self, start_key, end_key):
        result = []
        node = self.root
        while not node.is_leaf:
            i = 0
            while i < len(node.keys) and start_key >= node.keys[i]:
                i += 1
            node = node.children[i]
        while node is not None:
            i = 0
            while i < len(node.keys):
                key = node.keys[i]
                if key > end_key:
                    return result
                if key >= start_key:
                    result.append(node.rids[i])
                i += 1
            node = node.next
        return result
    
    def utilization(self):
        total_slots = self.node_count() * self.max_keys
        if total_slots == 0:
            return 0
        return self.key_count() / total_slots

    def validate(self):
        leaf_lvls = []
        leaf_nodes = []
        leaf_keys = []

        def check_node(node, depth, is_root, low, high):
            if len(node.keys) > self.max_keys:
                return False
            for i in range(1, len(node.keys)):
                if node.keys[i - 1] >= node.keys[i]:
                    return False

            if node.is_leaf:
                if len(node.children) != 0:
                    return False
                if len(node.rids) != len(node.keys):
                    return False
                if not is_root and len(node.keys) < self.min_leaf:
                    return False
                for key in node.keys:
                    if low is not None and key < low:
                        return False
                    if high is not None and key >= high:
                        return False
                leaf_lvls.append(depth)
                leaf_nodes.append(node)
                leaf_keys.extend(node.keys)
                return True

            if len(node.rids) != 0:
                return False
            if len(node.children) != len(node.keys) + 1:
                return False
            if not is_root and len(node.keys) < self.min_internal:
                return False
            for i in range(len(node.keys)):
                if self.min_key(node.children[i + 1]) != node.keys[i]:
                    return False
            for i in range(len(node.children)):
                child_low = low if i == 0 else node.keys[i - 1]
                child_high = high if i == len(node.keys) else node.keys[i]
                if not check_node(node.children[i], depth + 1, False, child_low, child_high):
                    return False
            return True

        if not check_node(self.root, 0, True, None, None):
            return False
        if len(set(leaf_lvls)) != 1:
            return False

        link_nodes = []
        link_keys = []
        seen = set()
        node = self.first_leaf
        while node is not None:
            if id(node) in seen:
                return False
            seen.add(id(node))
            link_nodes.append(node)
            link_keys.extend(node.keys)
            node = node.next

        if link_nodes != leaf_nodes:
            return False
        if link_keys != leaf_keys:
            return False
        return link_keys == sorted(link_keys)


def load_students(csv_path):
    records = []
    with open(csv_path, "r", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        for row in reader:
            row["Student ID"] = int(row["Student ID"])
            row["GPA"] = float(row["GPA"])
            row["Height"] = float(row["Height"])
            row["Weight"] = float(row["Weight"])
            records.append(row)
    return records
