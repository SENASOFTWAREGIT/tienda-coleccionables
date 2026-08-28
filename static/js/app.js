// Selector de platos: habilita la cantidad y recalcula el total estimado.
(() => {
  const checks = document.querySelectorAll(".chk-plato");
  const totalEl = document.getElementById("totalEstimado");
  if (!checks.length || !totalEl) return;

  const formato = new Intl.NumberFormat("es-CO", { minimumFractionDigits: 2 });

  const recalcular = () => {
    let total = 0;
    checks.forEach((check) => {
      const cantidad = document.getElementById(check.dataset.cantidad);
      cantidad.disabled = !check.checked;
      if (check.checked) {
        total += parseFloat(check.dataset.precio) * (parseInt(cantidad.value, 10) || 1);
      }
    });
    totalEl.textContent = "$ " + formato.format(total);
  };

  checks.forEach((check) => check.addEventListener("change", recalcular));
  document.querySelectorAll(".input-cantidad").forEach((input) =>
    input.addEventListener("input", recalcular)
  );
  recalcular();
})();

// Confirmación para las acciones destructivas.
document.querySelectorAll("form[data-confirmar]").forEach((form) => {
  form.addEventListener("submit", (evento) => {
    if (!window.confirm(form.dataset.confirmar)) evento.preventDefault();
  });
});
