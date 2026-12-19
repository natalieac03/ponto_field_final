interface AlertProps {
  message: string | null;
  type: "success" | "error";
}

export function Alert({ message, type }: AlertProps) {
  if (!message) return null;
  return <div role={type === "error" ? "alert" : "status"} className={`alert alert-${type}`}>{message}</div>;
}
