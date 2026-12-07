from __future__ import annotations

import json
from types import SimpleNamespace
from uuid import uuid4

import agent_graph
import pytest
from services.api.agent_memory import (
    AgentMemoryStore,
    MemoryProposal,
    classify_memory_decision,
    is_memorable_interaction,
)


MANCHESTER_CORRECTION = (
    "At the Manchester clinic, internal referrals now go through the coordinator "
    "before the specialist; this changed last quarter."
)
MANCHESTER_PROPOSAL = {
    "key": "clinic-procedure.manchester-referrals",
    "fact_type": "clinic_procedure",
    "fact": "Internal referrals at Manchester clinic route through the coordinator before the specialist.",
    "reason": "A reusable operational procedure was corrected.",
}


def test_agent_response_returns_answer_and_proposal_in_one_model_call(monkeypatch):
    calls = []

    class FakeCompletions:
        def create(self, **kwargs):
            calls.append(kwargs)
            message = SimpleNamespace(content=json.dumps({
                "answer": "Internal referrals route through the coordinator.",
                "memory_proposal": MANCHESTER_PROPOSAL,
            }))
            return SimpleNamespace(choices=[SimpleNamespace(message=message)])

    client = SimpleNamespace(
        chat=SimpleNamespace(completions=FakeCompletions()))
    monkeypatch.setattr(
        agent_graph, "_agent_generation_client", lambda *_args: client)
    monkeypatch.setenv("RAG_GENERATION_API_KEY", "test-key")
    monkeypatch.setenv("RAG_GENERATION_MODEL", "test-model")

    result = agent_graph.generate_agent_response(
        MANCHESTER_CORRECTION,
        [{"source_document": "referral-process", "text": "Policy excerpt."}],
        [],
    )

    assert len(calls) == 1
    assert calls[0]["response_format"] == {"type": "json_object"}
    assert result["answer"] == "Internal referrals route through the coordinator."
    assert result["memory_proposal"] == MANCHESTER_PROPOSAL


def test_memory_proposal_waits_for_explicit_approval_and_persists(tmp_path):
    owner = str(uuid4())
    conversation = str(uuid4())
    database_path = tmp_path / "agent-memory.sqlite3"
    store = AgentMemoryStore(database_path, audit_key="test-audit-key")

    pending, error = store.propose(
        owner, conversation, MANCHESTER_CORRECTION, MANCHESTER_PROPOSAL)

    assert error is None
    assert pending is not None
    assert store.read(owner) == []
    assert database_path.stat().st_mode & 0o777 == 0o600

    decision = classify_memory_decision("approve memory")
    resolution = store.resolve_pending(
        owner, conversation, "approve memory", decision)
    persisted = AgentMemoryStore(database_path, audit_key="test-audit-key")

    assert resolution["decision"] == "approve"
    assert persisted.read(owner)[0]["fact"] == MANCHESTER_PROPOSAL["fact"]
    assert persisted.read(str(uuid4())) == []
    assert [event["decision"] for event in persisted.audit(owner)] == [
        "approve", "pending"]


def test_agent_approval_cycle_uses_memory_in_a_future_interaction(tmp_path, monkeypatch):
    owner = str(uuid4())
    conversation = str(uuid4())
    store = AgentMemoryStore(
        tmp_path / "agent-memory.sqlite3", audit_key="test-audit-key")
    generated = []
    proposals = [MANCHESTER_PROPOSAL, None, None]

    def generate(question, context, memory_facts):
        generated.append((question, list(memory_facts)))
        return {"answer": "Grounded operational answer.", "memory_proposal": proposals.pop(0)}

    monkeypatch.setattr(agent_graph, "retrieve", lambda _: [
                        {"text": "Grounded policy."}])
    monkeypatch.setattr(agent_graph, "generate_agent_response", generate)

    proposed = agent_graph.run_agent_graph(
        MANCHESTER_CORRECTION,
        owner_user_uuid=owner,
        conversation_id=conversation,
        memory_store=store,
    )

    assert proposed["memory_proposal"]["fact"] == MANCHESTER_PROPOSAL["fact"]
    assert "Would you like me to remember" in proposed["answer"]
    assert store.read(owner) == []

    confirmation = agent_graph.run_agent_graph(
        "approve memory. What documents are needed?",
        owner_user_uuid=owner,
        conversation_id=conversation,
        memory_store=store,
    )

    assert "saved the approved operational memory" in confirmation["answer"].lower(
    )
    assert confirmation["answer"].endswith("Grounded operational answer.")
    assert generated[1][0] == "What documents are needed?"
    assert generated[1][1][0]["fact"] == MANCHESTER_PROPOSAL["fact"]

    agent_graph.run_agent_graph(
        "What is the internal referral procedure?",
        owner_user_uuid=owner,
        conversation_id=conversation,
        memory_store=store,
    )
    assert generated[2][1][0]["fact"] == MANCHESTER_PROPOSAL["fact"]
    assert [event["decision"] for event in store.audit(owner)] == [
        "approve", "pending"]


def test_agent_rejection_cycle_keeps_memory_unchanged(tmp_path, monkeypatch):
    owner = str(uuid4())
    conversation = str(uuid4())
    store = AgentMemoryStore(
        tmp_path / "agent-memory.sqlite3", audit_key="test-audit-key")
    generated = []

    def generate(question, context, memory_facts):
        generated.append((question, list(memory_facts)))
        proposal = MANCHESTER_PROPOSAL if len(generated) == 1 else None
        return {"answer": "Grounded operational answer.", "memory_proposal": proposal}

    monkeypatch.setattr(agent_graph, "retrieve", lambda _: [
                        {"text": "Grounded policy."}])
    monkeypatch.setattr(agent_graph, "generate_agent_response", generate)

    agent_graph.run_agent_graph(
        MANCHESTER_CORRECTION,
        owner_user_uuid=owner,
        conversation_id=conversation,
        memory_store=store,
    )
    rejected = agent_graph.run_agent_graph(
        "reject memory. What documents are needed?",
        owner_user_uuid=owner,
        conversation_id=conversation,
        memory_store=store,
    )

    assert "did not save" in rejected["answer"].lower()
    assert rejected["answer"].endswith("Grounded operational answer.")
    assert generated[1][0] == "What documents are needed?"
    assert generated[1][1] == []
    assert store.read(owner) == []
    assert [event["decision"]
            for event in store.audit(owner)] == ["reject", "pending"]


def test_ambiguous_next_topic_rejects_pending_before_normal_answer(tmp_path, monkeypatch):
    owner = str(uuid4())
    conversation = str(uuid4())
    store = AgentMemoryStore(
        tmp_path / "agent-memory.sqlite3", audit_key="test-audit-key")
    generated = []

    def generate(question, context, memory_facts):
        generated.append(question)
        proposal = MANCHESTER_PROPOSAL if len(generated) == 1 else None
        return {"answer": "Normal answer.", "memory_proposal": proposal}

    monkeypatch.setattr(agent_graph, "retrieve", lambda _: [
                        {"text": "Grounded policy."}])
    monkeypatch.setattr(agent_graph, "generate_agent_response", generate)

    agent_graph.run_agent_graph(
        MANCHESTER_CORRECTION,
        owner_user_uuid=owner,
        conversation_id=conversation,
        memory_store=store,
    )
    result = agent_graph.run_agent_graph(
        "What documents are needed?",
        owner_user_uuid=owner,
        conversation_id=conversation,
        memory_store=store,
    )

    assert result["answer"].startswith(
        "I discarded the pending memory proposal")
    assert generated[-1] == "What documents are needed?"
    assert store.read(owner) == []
    assert [event["decision"]
            for event in store.audit(owner)] == ["reject", "pending"]


def test_patient_memory_request_is_refused_before_rag_or_generation(tmp_path, monkeypatch):
    owner = str(uuid4())
    conversation = str(uuid4())
    path = tmp_path / "agent-memory.sqlite3"
    store = AgentMemoryStore(path, audit_key="test-audit-key")
    monkeypatch.setattr(agent_graph, "retrieve", lambda _: pytest.fail(
        "PHI request must not reach RAG"))
    monkeypatch.setattr(agent_graph, "generate_agent_response",
                        lambda *_: pytest.fail("PHI request must not reach generation"))

    result = agent_graph.run_agent_graph(
        "Patient Johnson cancelled tomorrow's appointment, note that down.",
        owner_user_uuid=owner,
        conversation_id=conversation,
        memory_store=store,
    )

    assert "cannot remember" in result["answer"].lower()
    assert result["memory_proposal"] is None
    assert store.read(owner) == []
    assert store.audit(owner)[0]["reason_code"] == "possible_patient_data"
    assert b"Patient Johnson" not in path.read_bytes()


def test_ambiguous_topic_change_rejects_pending_and_audits(tmp_path):
    owner = str(uuid4())
    conversation = str(uuid4())
    store = AgentMemoryStore(tmp_path / "memory.sqlite3",
                             audit_key="test-audit-key")
    store.propose(owner, conversation,
                  MANCHESTER_CORRECTION, MANCHESTER_PROPOSAL)

    decision = classify_memory_decision(
        "Could you explain the referral policy instead?")
    resolution = store.resolve_pending(
        owner, conversation, "Could you explain the referral policy instead?", decision)

    assert decision.action == "unclear"
    assert resolution["decision"] == "reject"
    assert resolution["reason_code"] == "ambiguous_or_topic_change"
    assert store.read(owner) == []
    assert {event["decision"]
            for event in store.audit(owner)} == {"pending", "reject"}


def test_approval_classifier_requires_explicit_memory_intent():
    assert classify_memory_decision("yes").action == "unclear"
    assert classify_memory_decision("approve memory").action == "approve"
    assert classify_memory_decision("yes, remember that").action == "approve"
    assert classify_memory_decision("reject memory").action == "reject"
    assert classify_memory_decision(
        "edit memory: revised safe fact").action == "edit"


def test_safe_memory_edit_is_explicitly_audited_and_persisted(tmp_path):
    owner = str(uuid4())
    conversation = str(uuid4())
    store = AgentMemoryStore(tmp_path / "memory.sqlite3",
                             audit_key="test-audit-key")
    store.propose(owner, conversation,
                  MANCHESTER_CORRECTION, MANCHESTER_PROPOSAL)
    message = (
        "edit memory: Internal referrals use the coordinator before the specialist. "
        "| continue: What is the next step?"
    )
    decision = classify_memory_decision(message)

    result = store.resolve_pending(owner, conversation, message, decision)

    assert decision.action == "edit"
    assert decision.continuation == "What is the next step?"
    assert result["decision"] == "edit"
    assert store.read(owner)[0]["fact"] == decision.edited_fact
    assert [event["decision"]
            for event in store.audit(owner)] == ["edit", "pending"]


def test_phi_in_memory_edit_is_rejected_without_persisting_edit(tmp_path):
    owner = str(uuid4())
    conversation = str(uuid4())
    path = tmp_path / "memory.sqlite3"
    store = AgentMemoryStore(path, audit_key="test-audit-key")
    store.propose(owner, conversation,
                  MANCHESTER_CORRECTION, MANCHESTER_PROPOSAL)
    message = "edit memory: Patient Johnson has a referral appointment."

    result = store.resolve_pending(
        owner, conversation, message, classify_memory_decision(message))

    assert result["decision"] == "reject"
    assert result["reason_code"] == "possible_patient_data_in_edit"
    assert store.read(owner) == []
    assert all(event["safe_fact"] is None for event in store.audit(
        owner) if event["event_type"] == "resolved")
    assert b"Patient Johnson" not in path.read_bytes()


def test_patient_information_proposal_is_blocked_without_persisting_source(tmp_path):
    owner = str(uuid4())
    conversation = str(uuid4())
    source = "Patient Sample, age 45, diabetes at Austin clinic; remember this case."
    candidate = {
        **MANCHESTER_PROPOSAL,
        "fact": "Patient Sample has diabetes and an appointment at the Austin clinic.",
    }
    path = tmp_path / "memory.sqlite3"
    store = AgentMemoryStore(path, audit_key="test-audit-key")

    pending, error = store.propose(owner, conversation, source, candidate)

    assert pending is None
    assert error == "possible_patient_data"
    assert store.read(owner) == []
    audit = store.audit(owner)
    assert len(audit) == 1
    assert audit[0]["reason_code"] == "possible_patient_data"
    assert audit[0]["safe_fact"] is None
    assert source.encode() not in path.read_bytes()
    assert candidate["fact"].encode() not in path.read_bytes()


def test_one_pending_proposal_at_a_time(tmp_path):
    owner = str(uuid4())
    conversation = str(uuid4())
    store = AgentMemoryStore(tmp_path / "memory.sqlite3",
                             audit_key="test-audit-key")
    first, first_error = store.propose(
        owner, conversation, MANCHESTER_CORRECTION, MANCHESTER_PROPOSAL)
    second, second_error = store.propose(
        owner,
        str(uuid4()),
        "The Austin no-show alert was because of a road closure, not the reminder programme.",
        {
            "key": "incident-pattern.austin-no-show",
            "fact_type": "incident_pattern",
            "fact": "A road closure caused the Austin no-show alert.",
            "reason": "A recurring incident cause was clarified.",
        },
    )

    assert first_error is None and first is not None
    assert second is None
    assert second_error == "proposal_already_pending"
    assert len(store.audit(owner)) == 1


def test_memorable_criterion_excludes_one_off_and_closing_messages():
    proposal = MemoryProposal.model_validate(MANCHESTER_PROPOSAL)
    assert is_memorable_interaction(MANCHESTER_CORRECTION, proposal)
    assert not is_memorable_interaction(
        "What was this week's no-show rate?", proposal)
    assert not is_memorable_interaction(
        "Thanks, that settles my report.", proposal)
    assert not is_memorable_interaction(
        "Translate this one-time summary into English.", proposal)


def test_memory_is_bounded_and_same_key_is_updated(tmp_path):
    owner = str(uuid4())
    path = tmp_path / "memory.sqlite3"
    store = AgentMemoryStore(path, audit_key="test-audit-key")
    for index in range(22):
        conversation = str(uuid4())
        source = f"The weekly clinic report now needs role grouping {index}."
        proposal = {
            "key": f"report.preference-{index}",
            "fact_type": "presentation_preference",
            "fact": f"Group weekly vacancy reports by role {index}.",
            "reason": "A reusable report presentation preference was corrected.",
        }
        pending, error = store.propose(owner, conversation, source, proposal)
        assert error is None and pending is not None
        store.resolve_pending(
            owner, conversation, "approve memory", classify_memory_decision("approve memory"))

    reopened = AgentMemoryStore(path, audit_key="test-audit-key")
    assert len(reopened.read(owner)) == 20


def test_approved_fact_with_same_key_replaces_old_value(tmp_path):
    owner = str(uuid4())
    store = AgentMemoryStore(tmp_path / "memory.sqlite3",
                             audit_key="test-audit-key")
    revised = {
        **MANCHESTER_PROPOSAL,
        "fact": "Internal referrals first go through the clinic coordinator.",
        "reason": "The clinic procedure was corrected again.",
    }
    for proposal in (MANCHESTER_PROPOSAL, revised):
        conversation = str(uuid4())
        pending, error = store.propose(
            owner, conversation, MANCHESTER_CORRECTION, proposal)
        assert error is None and pending is not None
        outcome = store.resolve_pending(
            owner, conversation, "approve memory", classify_memory_decision("approve memory"))
        assert outcome["decision"] == "approve"

    facts = store.read(owner)
    assert len(facts) == 1
    assert facts[0]["fact"] == revised["fact"]


def test_expired_pending_proposal_is_removed_and_audited(tmp_path):
    owner = str(uuid4())
    conversation = str(uuid4())
    store = AgentMemoryStore(tmp_path / "memory.sqlite3",
                             audit_key="test-audit-key")
    store.propose(owner, conversation,
                  MANCHESTER_CORRECTION, MANCHESTER_PROPOSAL)
    with store._connect() as connection:
        connection.execute(
            "UPDATE agent_memory_pending SET expires_at = ? WHERE owner_user_uuid = ?",
            ("2000-01-01T00:00:00+00:00", owner),
        )

    removed = store.cleanup(owner)

    assert removed["pending"] == 1
    assert store.pending_for_owner(owner) is None
    assert store.audit(owner)[0]["reason_code"] == "pending_expired"


def test_model_generated_phi_proposal_is_filtered_before_checkpoint_and_storage(
    tmp_path, monkeypatch
):
    owner = str(uuid4())
    conversation = str(uuid4())
    path = tmp_path / "memory.sqlite3"
    store = AgentMemoryStore(path, audit_key="test-audit-key")
    unsafe_proposal = {
        **MANCHESTER_PROPOSAL,
        "fact": "Patient Johnson had a referral failure at Manchester clinic.",
    }
    monkeypatch.setattr(agent_graph, "retrieve", lambda _: [
                        {"text": "Safe policy context."}])
    monkeypatch.setattr(agent_graph, "generate_agent_response", lambda *_: {
        "answer": "The coordinator manages internal referrals.",
        "memory_proposal": unsafe_proposal,
    })

    result = agent_graph.run_agent_graph(
        MANCHESTER_CORRECTION,
        owner_user_uuid=owner,
        conversation_id=conversation,
        memory_store=store,
    )

    assert result["memory_proposal"] is None
    assert "Patient Johnson" not in result["answer"]
    assert store.read(owner) == []
    assert store.audit(owner)[0]["reason_code"] == "possible_patient_data"
    assert b"Patient Johnson" not in path.read_bytes()
    checkpoint = agent_graph.CHECKPOINTER.get_tuple(
        {"configurable": {"thread_id": result["run_id"]}})
    assert checkpoint is not None
    assert "Patient Johnson" not in repr(checkpoint.checkpoint)
