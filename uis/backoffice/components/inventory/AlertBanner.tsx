"use client";

/**
 * Reusable alert/error component with accessible `role="alert"`.
 */
interface AlertBannerProps {
  type: "error" | "success" | "info" | "warning";
  message: string;
  onDismiss?: () => void;
}

const styles: Record<string, string> = {
  error: "bg-red-50 border-red-300 text-red-800",
  success: "bg-emerald-50 border-emerald-300 text-emerald-800",
  info: "bg-blue-50 border-blue-300 text-blue-800",
  warning: "bg-amber-50 border-amber-300 text-amber-800",
};

export default function AlertBanner({ type, message, onDismiss }: AlertBannerProps) {
  if (!message) return null;

  return (
    <div
      role="alert"
      className={`rounded-md border px-4 py-3 text-sm ${styles[type]}`}
    >
      <div className="flex items-start gap-2">
        <span className="flex-1">{message}</span>
        {onDismiss && (
          <button
            type="button"
            onClick={onDismiss}
            className="font-bold leading-none opacity-70 hover:opacity-100"
            aria-label="Dismiss"
          >
            &times;
          </button>
        )}
      </div>
    </div>
  );
}

/**
 * Inline error message for form fields.
 */
export function InlineError({ message }: { message: string }) {
  if (!message) return null;
  return (
    <p role="alert" className="mt-1 text-sm text-red-600">
      {message}
    </p>
  );
}