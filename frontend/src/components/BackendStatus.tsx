type BackendStatusValue = "checking" | "connected" | "unavailable";

type BackendStatusProps = { status: BackendStatusValue };

export function BackendStatus({ status }: BackendStatusProps) {
  return (
    <p className={`backend-status ${status}`} role="status">
      <span aria-hidden="true">●</span>{" "}
      {status === "checking" && "Checking local backend…"}
      {status === "connected" && "Local backend connected"}
      {status === "unavailable" &&
        "Local backend unavailable — start FastAPI on port 8000"}
    </p>
  );
}
