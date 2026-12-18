"use client";

import { useEffect, useState, useCallback } from "react";
import { useParams, useRouter } from "next/navigation";
import { getCandidate, patchCandidate, updateCandidate, listNotes, addNote, deleteNote } from "@/lib/talent-api";
import type { Candidate, CreateCandidatePayload, Note } from "@/types";
import { CandidateForm } from "@/components/CandidateForm";
import { LoadingPage, ErrorBanner, SuccessBanner } from "@/components/StatusBanners";
import { getStatusColor, getStageColor } from "@/lib/colors";
import { NoteItem } from "@/components/NoteItem";
import { NoteForm } from "@/components/NoteForm";

const STATUS_OPTIONS = [
  { value: "received", label: "Received" },
  { value: "in_progress", label: "In progress" },
  { value: "selected", label: "Selected" },
  { value: "discarded", label: "Discarded" },
];

const STAGE_OPTIONS = [
  { value: "pending", label: "Pending review" },
  { value: "review", label: "Under review" },
  { value: "personal_interview", label: "Personal interview" },
  { value: "technical_interview", label: "Technical interview" },
  { value: "offer_presented", label: "Offer presented" },
];

export default function CandidateDetailPage() {
  const params = useParams();
  const router = useRouter();
  const id = params.id as string;

  const [candidate, setCandidate] = useState<Candidate | null>(null);
  const [notes, setNotes] = useState<Note[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Status/stage update
  const [updating, setUpdating] = useState(false);
  const [updateSuccess, setUpdateSuccess] = useState<string | null>(null);
  const [updateError, setUpdateError] = useState<string | null>(null);

  // Notes
  const [notesError, setNotesError] = useState<string | null>(null);

  // Edit candidate (PUT)
  const [showEditForm, setShowEditForm] = useState(false);
  const [editSuccess, setEditSuccess] = useState<string | null>(null);
  const [editError, setEditError] = useState<string | null>(null);

  // Fetch data
  const fetchData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [candidateData, notesResponse] = await Promise.all([
        getCandidate(id),
        listNotes(id),
      ]);
      setCandidate(candidateData);
      setNotes(notesResponse.data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load candidate");
    } finally {
      setLoading(false);
    }
  }, [id]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  // Update status or stage via PATCH
  const handlePatch = async (field: "status" | "stage", value: string) => {
    setUpdating(true);
    setUpdateSuccess(null);
    setUpdateError(null);
    try {
      const updated = await patchCandidate(id, { [field]: value });
      setCandidate(updated);
      setUpdateSuccess(
        field === "status" ? "Status updated successfully" : "Stage updated successfully"
      );
    } catch (err) {
      setUpdateError(err instanceof Error ? err.message : `Failed to update ${field}`);
    } finally {
      setUpdating(false);
    }
  };

  // Add note
  const handleAddNote = async (content: string) => {
    setNotesError(null);
    try {
      const newNote = await addNote(id, { content });
      setNotes((prev) => [...prev, newNote]);
    } catch (err) {
      setNotesError(err instanceof Error ? err.message : "Failed to add note");
      throw err;
    }
  };

  // Delete note
  const handleDeleteNote = async (noteId: string) => {
    setNotesError(null);
    try {
      await deleteNote(id, noteId);
      setNotes((prev) => prev.filter((n) => n.id !== noteId));
    } catch (err) {
      setNotesError(err instanceof Error ? err.message : "Failed to delete note");
    }
  };

  // Update full candidate via PUT
  const handleUpdate = async (payload: CreateCandidatePayload) => {
    setEditError(null);
    setEditSuccess(null);
    try {
      const updated = await updateCandidate(id, payload);
      setCandidate(updated);
      setEditSuccess("Candidate updated successfully!");
      setShowEditForm(false);
    } catch (err) {
      setEditError(err instanceof Error ? err.message : "Failed to update candidate");
      throw err;
    }
  };

  if (loading) return <LoadingPage />;
  if (error) return (
    <div className="flex items-center gap-4 p-4">
      <ErrorBanner message={error} />
      <button onClick={fetchData} className="px-4 py-2 bg-blue-600 text-white rounded hover:bg-blue-700">
        Retry
      </button>
    </div>
  );
  if (!candidate) return <ErrorBanner message="Candidate not found" />;

  return (
    <div className="space-y-6">
      {/* Back link */}
      <div className="mb-4">
        <button
          className="btn btn-secondary"
          onClick={() => router.push("/talent-pipeline-tracker")}
        >
          &larr; Back to list
        </button>
      </div>

      {/* Candidate info */}
      <div className="rounded-xl border border-[var(--color-border)] bg-[var(--color-card)] p-6 shadow-sm">
        <h2 className="text-xl font-bold mb-1">{candidate.full_name}</h2>
        <p className="text-sm text-[var(--color-text-muted)] mb-4">{candidate.position}</p>

        <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-sm">
          <Field label="Email" value={candidate.email} />
          <Field label="Phone" value={candidate.phone} />
          <Field
            label="LinkedIn"
            value={candidate.linkedin_url ? (
              <a href={candidate.linkedin_url} target="_blank" rel="noopener noreferrer" className="text-blue-600 underline">
                Profile
              </a>
            ) : "—"}
          />
          <Field
            label="CV"
            value={candidate.cv_url ? (
              <a href={candidate.cv_url} target="_blank" rel="noopener noreferrer" className="text-blue-600 underline">
                View CV
              </a>
            ) : "—"}
          />
          <Field label="Years of Exp." value={candidate.experience_years.toString()} />
          <Field label="Applied At" value={new Date(candidate.applied_at).toLocaleDateString()} />
          <Field label="Notes" value={candidate.notes_count.toString()} />
          <Field label="ID" value={candidate.id} />
        </div>
      </div>

      {/* Edit button */}
      <div className="text-right mb-4">
        <button
          className="btn btn-secondary"
          onClick={() => setShowEditForm(!showEditForm)}
        >
          {showEditForm ? "Cancel Editing" : "Edit Candidate"}
        </button>
      </div>

      {/* Edit form */}
      {showEditForm && (
        <div className="rounded-xl border border-[var(--color-border)] bg-[var(--color-card)] p-6 shadow-sm">
          <h3 className="text-lg font-semibold mb-4">Edit Candidate</h3>
          {editSuccess && <SuccessBanner message={editSuccess} />}
          {editError && <ErrorBanner message={editError} />}
          <CandidateForm
            initial={candidate}
            onSubmit={handleUpdate}
            onCancel={() => setShowEditForm(false)}
            statusOptions={STATUS_OPTIONS}
            stageOptions={STAGE_OPTIONS}
          />
        </div>
      )}

      {/* Status & Stage controls */}
      <div className="rounded-xl border border-[var(--color-border)] bg-[var(--color-card)] p-6 shadow-sm">
        <h3 className="text-lg font-semibold mb-3">Status &amp; Stage</h3>

        {updateSuccess && <SuccessBanner message={updateSuccess} />}
        {updateError && <ErrorBanner message={updateError} />}

        <div className="flex gap-4 flex-wrap">
          {/* Status */}
          <div>
            <label className="block text-xs font-semibold text-[var(--color-text-muted)] mb-1">
              Status
            </label>
            <select
              className="select"
              style={{
                width: "200px",
                background: getStatusColor(candidate.status).bg,
                color: getStatusColor(candidate.status).text,
              }}
              value={candidate.status}
              onChange={(e) => handlePatch("status", e.target.value)}
              disabled={updating}
            >
              {STATUS_OPTIONS.map((opt) => {
                const c = getStatusColor(opt.value);
                return (
                  <option key={opt.value} value={opt.value} style={{ background: c.bg, color: c.text }}>
                    {opt.label}
                  </option>
                );
              })}
            </select>
          </div>

          {/* Stage */}
          <div>
            <label className="block text-xs font-semibold text-[var(--color-text-muted)] mb-1">
              Stage
            </label>
            <select
              className="select"
              style={{
                width: "200px",
                background: getStageColor(candidate.stage).bg,
                color: getStageColor(candidate.stage).text,
              }}
              value={candidate.stage}
              onChange={(e) => handlePatch("stage", e.target.value)}
              disabled={updating}
            >
              {STAGE_OPTIONS.map((opt) => {
                const c = getStageColor(opt.value);
                return (
                  <option key={opt.value} value={opt.value} style={{ background: c.bg, color: c.text }}>
                    {opt.label}
                  </option>
                );
              })}
            </select>
          </div>
        </div>
      </div>

      {/* Notes */}
      <div className="rounded-xl border border-[var(--color-border)] bg-[var(--color-card)] p-6 shadow-sm">
        <h3 className="text-lg font-semibold mb-3">Notes</h3>

        {notesError && <ErrorBanner message={notesError} />}

        <NoteForm onSubmit={handleAddNote} />

        <div className="mt-4">
          {notes.length === 0 && (
            <p className="text-sm text-[var(--color-text-muted)]">
              No notes yet. Add one above.
            </p>
          )}
          {notes.map((note) => (
            <NoteItem key={note.id} note={note} onDelete={handleDeleteNote} />
          ))}
        </div>
      </div>
    </div>
  );
}

function Field({ label, value }: { label: string; value: React.ReactNode }) {
  return (
    <div className="flex flex-col">
      <span className="text-xs font-semibold uppercase tracking-wider text-[var(--color-text-muted)]">
        {label}
      </span>
      <span className="text-sm">{value}</span>
    </div>
  );
}
