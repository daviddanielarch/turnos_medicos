export default function Spinner({ large = false, light = false }: { large?: boolean; light?: boolean }) {
    return (
        <span
            className={`spinner${large ? " spinner-large" : ""}${light ? " spinner-light" : ""}`}
            role="status"
            aria-label="Cargando"
        />
    );
}
