from datetime import datetime


# -------------------------
# Dummy classes
# -------------------------
class DummyUser:
    def __init__(self, email):
        self.email = email


class DummyComment:
    def __init__(self, id, content, number_ticket, users, parent=None):
        self.id = id
        self.content = content
        self.number_ticket = number_ticket
        self.users = users
        self.parent = parent
        self.parent_id = parent.id if parent else None
        self.created_at = datetime.now()
        self.likes = []
        self.replies = []


class DummyCommentLike:
    def __init__(self, comment_id, user_email):
        self.comment_id = comment_id
        self.user_email = user_email


# -------------------------
# Logic-only functions
# -------------------------


MAX_REPLY_DEPTH = 3


def get_depth(comment, depth=1):
    if not comment.parent:
        return depth
    return get_depth(comment.parent, depth + 1)


def create_comment_logic(comment, users, tickets, all_comments=None):
    all_comments = all_comments or []

    # Parent check
    parent = comment.parent
    if parent and parent not in all_comments:
        return "Parent comment not found"

    # Depth check
    if parent:
        depth = get_depth(parent)
        if depth >= MAX_REPLY_DEPTH:
            return f"Max reply depth is {MAX_REPLY_DEPTH}"

    # User check
    if comment.users.email not in users:
        return "User not found"

    # Ticket check
    if comment.number_ticket not in tickets:
        return "Ticket not found"

    return "Comment created"


def like_comment_logic(comment, user_email):
    if user_email in [like.user_email for like in comment.likes]:
        return "Already liked"
    comment.likes.append(DummyCommentLike(comment.id, user_email))
    return "Comment liked"


def unlike_comment_logic(comment, user_email):
    like = next((u for u in comment.likes if u.user_email == user_email), None)
    if not like:
        return "Like not found"
    comment.likes.remove(like)
    return "Comment unliked"


def get_comments_by_ticket_logic(comments, skip=0, limit=10):
    # Build tree
    comment_children = {c.id: [] for c in comments}
    for c in comments:
        if c.parent_id:
            comment_children[c.parent_id].append(c)

    def build_tree(c):
        return {
            "id": c.id,
            "content": c.content,
            "replies": [build_tree(r) for r in comment_children.get(c.id, [])],
        }

    top_level = [c for c in comments if c.parent_id is None][skip : skip + limit]
    return [build_tree(c) for c in top_level]


# -------------------------
# Tests
# -------------------------


def test_create_comment_logic_success():
    users = ["user@example.com"]
    tickets = ["TICKET-001"]
    user = DummyUser("user@example.com")
    comment = DummyComment(1, "Test comment", "TICKET-001", user)
    result = create_comment_logic(comment, users, tickets)
    assert result == "Comment created"


def test_create_comment_logic_user_not_found():
    users = ["other@example.com"]
    tickets = ["TICKET-001"]
    user = DummyUser("user@example.com")
    comment = DummyComment(1, "Test comment", "TICKET-001", user)
    result = create_comment_logic(comment, users, tickets)
    assert result == "User not found"


def test_create_comment_logic_parent_depth():
    users = ["user@example.com"]
    tickets = ["TICKET-001"]
    user = DummyUser("user@example.com")
    # Chain panjang: Parent1 -> Parent2 -> Parent3
    parent1 = DummyComment(0, "Parent1", "TICKET-001", user)
    parent2 = DummyComment(1, "Parent2", "TICKET-001", user, parent=parent1)
    parent3 = DummyComment(2, "Parent3", "TICKET-001", user, parent=parent2)
    comment = DummyComment(3, "Child", "TICKET-001", user, parent=parent3)
    all_comments = [parent1, parent2, parent3]  # Jangan masukkan comment baru

    result = create_comment_logic(comment, users, tickets, all_comments)
    assert result == "Max reply depth is 3"


def test_like_unlike_comment_logic():
    user = DummyUser("user@example.com")
    comment = DummyComment(1, "Test", "TICKET-001", user)
    # Like
    result_like = like_comment_logic(comment, "user@example.com")
    assert result_like == "Comment liked"
    # Duplicate like
    result_like2 = like_comment_logic(comment, "user@example.com")
    assert result_like2 == "Already liked"
    # Unlike
    result_unlike = unlike_comment_logic(comment, "user@example.com")
    assert result_unlike == "Comment unliked"
    # Unlike again
    result_unlike2 = unlike_comment_logic(comment, "user@example.com")
    assert result_unlike2 == "Like not found"


def test_get_comments_by_ticket_logic_tree():
    user = DummyUser("user@example.com")
    root = DummyComment(1, "Root", "TICKET-001", user)
    reply = DummyComment(2, "Reply", "TICKET-001", user, parent=root)
    root.replies.append(reply)
    comments = [root, reply]
    tree = get_comments_by_ticket_logic(comments)
    assert tree[0]["content"] == "Root"
    assert tree[0]["replies"][0]["content"] == "Reply"
