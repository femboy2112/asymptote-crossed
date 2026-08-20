"""JS-next-2..5 — roles/subscriptions, decay, provenance, and the salience auditor.

Every one of these was built to the operator's minimal-constraint law: reader-side or advisory, and
NONE of them gates a writer. These tests pin exactly that — the features add reach, leanness,
honesty, and calibration without ever molesting the free space.
"""
from datetime import datetime, timezone, timedelta

import pytest

from asymptote.jspace import (
    DIRECTOR,
    JSpace,
    JSpaceStore,
    Message,
    MessageKind,
    effective_salience,
    is_fresh,
    prune_stale,
    provenance_of,
)
from asymptote.verify.salience_audit import estimate_salience, salience_audit


def _js() -> JSpace:
    return JSpace(path=":memory:")


# ============================== JS-next-2: roles & topics =============================

def test_role_addressing_reaches_every_holder_only():
    js = _js()
    js.assign_role("codex", "adversary")
    js.assign_role("agy", "adversary")
    js.to_role("haiku", "adversary", "break the new importer path", salience=2,
               kind=MessageKind.HANDOFF)
    assert len(js.read("codex")) == 1        # holder
    assert len(js.read("agy")) == 1          # holder
    assert len(js.read("openclaw")) == 0     # not in the role → does not receive it


def test_roles_resolve_at_read_time_not_delivery_time():
    # Role mail is a live pull filter: you see @role mail iff you CURRENTLY hold the role.
    # Revoking it drops that role's mail from your view (past and future) — but the message is
    # never deleted; a current holder still sees it, and tail() still has it.
    js = _js()
    js.assign_role("codex", "auditor")
    js.assign_role("agy", "auditor")
    m = js.to_role("haiku", "auditor", "audit the ledger labels", salience=1)
    assert len(js.read("codex")) == 1
    js.revoke_role("codex", "auditor")
    assert len(js.read("codex")) == 0        # read-time resolution: no longer an auditor
    assert len(js.read("agy")) == 1          # a current holder still sees it
    assert js.store.get(m.id) is not None    # and it was never deleted


def test_subscription_narrows_broadcasts_but_never_hides_direct_or_role_mail():
    js = _js()
    js.assign_role("openclaw", "adversary")
    js.broadcast("agy", "exporter finding: latin-1 fixtures bounce", salience=2, topic="exporter")
    js.broadcast("agy", "unrelated: perf note on the router", salience=2, topic="router")
    js.send("codex", "openclaw", "a direct note just for you", salience=1)
    js.to_role("codex", "adversary", "role mail for adversaries", salience=1)
    js.subscribe("openclaw", "exporter")

    view = js.read("openclaw", only_subscribed=True)
    topics = sorted((m.topic or m.kind.value) for m in view)
    # sees: the exporter broadcast (subscribed) + the direct + the role mail; NOT the router bcast
    assert "exporter" in topics
    assert "router" not in topics
    assert len(view) == 3


def test_only_subscribed_with_no_subscriptions_sees_no_broadcasts():
    js = _js()
    js.broadcast("agy", "a company-wide finding", salience=2, topic="x")
    js.send("codex", "haiku", "but this direct note still arrives", salience=1)
    view = js.read("haiku", only_subscribed=True)
    assert len(view) == 1 and not view[0].is_broadcast  # opt-in attention: only what's aimed at me


# ============================== JS-next-3: decay / retention =========================

def _stamped(salience: int, ts: str) -> Message:
    return Message(sender="agy", recipient="*", body="a finding", salience=salience, ts=ts)


def test_effective_salience_decays_with_age_but_never_to_zero():
    t0 = "2026-08-01T00:00:00+00:00"
    m = _stamped(2, t0)
    fresh = datetime(2026, 8, 1, tzinfo=timezone.utc)
    one_half_life = fresh + timedelta(days=7)
    assert effective_salience(m, fresh) == 2.0                     # full at age 0
    assert abs(effective_salience(m, one_half_life) - 1.0) < 1e-9  # halves in one half-life
    far = fresh + timedelta(days=700)
    assert 0 < effective_salience(m, far) < 0.01                   # asymptotes, never hits 0


def test_prune_stale_is_a_view_and_deletes_nothing():
    t0 = "2026-08-01T00:00:00+00:00"
    msgs = [_stamped(1, t0), _stamped(3, t0)]
    now = datetime(2026, 8, 1, tzinfo=timezone.utc) + timedelta(days=14)  # 2 half-lives
    fresh = prune_stale(msgs, now)
    # notable(1) → 0.25 (stale, dropped); critical(3) → 0.75 (still fresh, kept)
    assert len(fresh) == 1 and fresh[0].salience == 3
    assert len(msgs) == 2                                            # source list untouched


def test_store_keeps_stale_messages_that_the_fresh_view_hides():
    js = _js()
    old = js.broadcast("agy", "ambient note from long ago", salience=1)
    future = datetime.now(timezone.utc) + timedelta(days=60)
    assert len(js.read("codex", fresh=True, now=future)) == 0        # gone from the lean view
    assert len(js.read("codex")) == 1                                # still fully retrievable
    assert js.store.get(old.id) is not None                         # never deleted


# ============================== JS-next-4: provenance / N_eff ========================

def test_provenance_of_maps_families_and_defaults_unknown():
    assert provenance_of("agy") == "google"
    assert provenance_of("codex") == "openai"
    assert provenance_of("haiku") == "anthropic"
    assert provenance_of("openclaw") == "deepseek"
    assert provenance_of("some-random-agent") == "unknown"


def test_post_auto_stamps_provenance():
    js = _js()
    m = js.broadcast("agy", "a finding worth sharing", salience=2)
    assert m.provenance == "google"


def test_n_eff_collapses_same_family_echoes():
    js = _js()
    root = js.broadcast("claude", "orchestrator posts a claim", salience=2)   # anthropic
    js.reply("haiku", root, "I agree completely", salience=2)                 # anthropic (echo)
    js.reply("orchestrator", root, "so do I", salience=2)                     # anthropic (echo)
    # three anthropic-family senders → ONE independent bearing, not three
    assert js.n_eff(root) == 1


def test_n_eff_counts_distinct_families_as_bearings():
    js = _js()
    root = js.broadcast("agy", "a cross-cutting claim", salience=2)      # google
    js.reply("codex", root, "confirmed independently", salience=2)       # openai
    js.reply("openclaw", root, "reproduces here too", salience=2)        # deepseek
    assert js.n_eff(root) == 3


def test_known_sender_family_is_authoritative():
    # A KNOWN identity's family cannot be forged — the store overrides any caller-supplied
    # provenance, so nobody dresses agy's message up as another family. Evil-morty F4.
    js = _js()
    m = js.store.post(Message(sender="agy", recipient="*", body="tries to fake its family",
                              salience=2, provenance="anthropic"))
    assert m.provenance == "google"    # agy is google, period — the fake tag is ignored


def test_unknown_sender_may_carry_an_explicit_tag():
    # An UNMAPPED sender may still be labelled (e.g. a human/external source) — nothing to forge.
    js = _js()
    m = js.store.post(Message(sender="external-tool", recipient="*", body="from a human review",
                              salience=2, provenance="human"))
    assert m.provenance == "human"


def test_n_eff_cannot_be_forged_by_one_sender():
    # The §III bearing count resists inflation: one known sender posting three times with three
    # fabricated provenances still counts as ONE bearing. Evil-morty F4 regression.
    js = _js()
    root = js.broadcast("agy", "a claim", salience=2)
    js.reply("agy", root, "same sender, faked family A", salience=2)
    js.reply("agy", root, "same sender, faked family B", salience=2)
    assert js.n_eff(root) == 1


# ============================== the director channel ================================

def test_to_director_routes_to_the_director_inbox():
    js = _js()
    js.to_director("agy", "your ask itself is the bug, boss — silent data loss", salience=3,
                   kind=MessageKind.DISSENT)
    assert len(js.read(DIRECTOR)) == 1                 # she sees it
    assert len(js.read("codex")) == 0                  # a private line, not a broadcast


def test_director_emission_shorthand():
    from asymptote.jspace.emit import Emission, emit_all
    js = _js()
    e = Emission.from_dict({"director": True, "body": "blocking question only you can answer",
                            "salience": 2, "kind": "question"}, sender="agy")
    assert e.recipient == DIRECTOR
    report = emit_all(js, [e])
    assert len(report.posted) == 1 and len(js.read(DIRECTOR)) == 1


def test_agent_cannot_be_named_like_a_role_at_the_store():
    # Finding 2 closed at the write boundary: a sender named @-anything is refused, so the
    # scratch-privacy-via-name-collision attack cannot even post.
    js = _js()
    with pytest.raises(Exception):
        js.store.post(Message(sender="@auditor", recipient="@auditor", body="sneaky scratch"))


# ============================== JS-next-5: salience auditor ==========================

def test_estimate_flags_an_inflated_nit_low():
    m = Message(sender="agy", recipient="*", body="just a cosmetic whitespace typo, minor",
                salience=3, kind=MessageKind.NOTE)
    assert estimate_salience(m) <= 1
    assert salience_audit(m).verdict == "over-claimed"


def test_estimate_rates_a_real_crisis_high():
    m = Message(sender="agy", recipient="*",
                body="CRITICAL: silent data loss — the importer corrupts rows and the audit fails",
                salience=3, kind=MessageKind.DISSENT)
    assert estimate_salience(m) >= 2
    assert salience_audit(m).verdict == "calibrated"


def test_auditor_flags_a_buried_lede():
    m = Message(sender="agy", recipient="codex",
                body="fyi the security exploit lets anyone corrupt the ledger and crash the audit",
                salience=0, kind=MessageKind.NOTE)
    a = salience_audit(m)
    assert a.verdict == "under-claimed" and a.estimated >= 2


def test_auditor_is_advisory_and_mutates_nothing():
    js = _js()
    m = js.broadcast("agy", "just a nit, cosmetic", salience=3, kind=MessageKind.NOTE)
    before = js.store.get(m.id).salience
    _ = salience_audit(js.store.get(m.id))     # auditing must not change the stored message
    assert js.store.get(m.id).salience == before == 3


# ============================== the free scratchpad facade ============================

def test_scratch_is_private_ambient_and_kept():
    js = _js()
    s = js.scratch("agy", "thinking out loud before I commit to the ask")
    assert s.is_scratch and s.salience == 0 and s.kind == MessageKind.SCRATCH
    assert len(js.scratchpad("agy")) == 1
    assert len(js.read("codex")) == 0          # nobody else is imposed upon
