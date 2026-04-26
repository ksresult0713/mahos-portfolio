const modalRoot = document.getElementById("modal-root");

document.addEventListener("click", handleClick);
document.addEventListener("submit", handleSubmit);

function handleClick(event) {
  const link = event.target.closest("[data-link-path]");
  if (!link) return;

  const path = link.dataset.linkPath;
  if (!path || path.startsWith("http")) return;

  if (path.startsWith("studio-modal://")) {
    event.preventDefault();
    openModal(path.replace("studio-modal://", ""));
    return;
  }

  if (path === "studio-action://modal-close") {
    event.preventDefault();
    closeModal();
    return;
  }

  closeModal();
}

function handleSubmit(event) {
  const form = event.target.closest("form[data-success-modal]");
  if (!form) return;
  event.preventDefault();
  openModal(form.dataset.successModal);
}

function openModal(id) {
  const template = document.getElementById(`modal-template-${id}`);
  if (!template) return;
  const layer = document.createElement("div");
  layer.className = "modal-layer";
  layer.setAttribute("role", "dialog");
  layer.setAttribute("aria-modal", "true");
  layer.appendChild(template.content.cloneNode(true));
  modalRoot.replaceChildren(layer);
}

function closeModal() {
  modalRoot.replaceChildren();
}
