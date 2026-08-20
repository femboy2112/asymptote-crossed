"""Two independent computing paths must AGREE on the chatter covenant, everywhere.

Path 1: `schema.check_manufactured_chatter` (imperative rule-list).
Path 2: `verify.jspace_oracle.is_deliverable` (declarative predicates, own body measure).

Cross-checked over an exhaustive grid of message shapes. Agreement across the whole grid
confirms the guard by two paths that each COMPUTE (charter §II). One disagreement fails
loudly and localizes the ambiguity.
"""
from asymptote.jspace.schema import (
    BROADCAST, DIRECTOR, Message, MessageKind, check_manufactured_chatter,
)
from asymptote.verify.jspace_oracle import is_deliverable

SENDERS = ["a", "", BROADCAST, "@role"]                    # BROADCAST + @role exercise W3
RECIPIENTS = ["b", BROADCAST, "", "a", "@ops", DIRECTOR]   # "a"=self-talk, "@ops"=role floor, director
BODIES = ["a real message body", "", "hi"]                 # valid / empty / too-short
SALIENCES = [-1, 0, 1, 3, 4]
KINDS = [MessageKind.NOTE, MessageKind.ANSWER, MessageKind.FINDING, MessageKind.ACK]
REPLIES = [None, 7]


def test_two_paths_agree_exhaustive():
    checked = 0
    disagreements = []
    for sender in SENDERS:
        for recipient in RECIPIENTS:
            for body in BODIES:
                for sal in SALIENCES:
                    for kind in KINDS:
                        for reply in REPLIES:
                            m = Message(sender=sender, recipient=recipient, body=body,
                                        salience=sal, kind=kind, in_reply_to=reply)
                            path1 = check_manufactured_chatter(m) == []
                            path2 = is_deliverable(m)
                            if path1 != path2:
                                disagreements.append(
                                    (sender, recipient, body, sal, kind.value, reply, path1, path2)
                                )
                            checked += 1
    assert checked == (4 * 6 * 3 * 5 * 4 * 2)
    assert not disagreements, f"{len(disagreements)} disagreement(s), e.g. {disagreements[:3]}"
