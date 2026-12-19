/**
 * Burzum Beer - Frontend
 * Conecta la UI con la API FastAPI (http://localhost:8000/api).
 */

const API_BASE = "http://localhost:8000/api";

// ---------------------------------------------------------------------------
// Estado local (solo UI)
// ---------------------------------------------------------------------------
const state = {
  productos: [],
  mesas: [],
  mesaSeleccionadaId: null,
  // Comanda local por mesa: { [mesaId]: [{nombre, cantidad, subtotal}] }
  comandas: {},
  filtroActual: "todos",
};

// ---------------------------------------------------------------------------
// Utilidades
// ---------------------------------------------------------------------------

function $(id) {
  return document.getElementById(id);
}

function formatoCOP(valor) {
  return `$${Number(valor).toLocaleString("es-CO", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })}`;
}

function categoriaAFiltro(categoria) {
  const c = (categoria || "").toLowerCase();
  if (c.includes("cerveza")) return "cervezas";
  if (c.includes("comida")) return "comida";
  if (c.includes("promo")) return "promos";
  return "otros";
}

function etiquetaCategoria(categoria) {
  const c = (categoria || "").toLowerCase();
  if (c.includes("cerveza")) return "Cerveza";
  if (c.includes("comida")) return "Comida";
  if (c.includes("promo")) return "Promo";
  return categoria || "Producto";
}

function unidadParaProducto(producto) {
  return categoriaAFiltro(producto.categoria) === "cervezas" ? "ml" : "unidades";
}

function setFeedback(el, mensaje, tipo = "") {
  if (!el) return;
  el.textContent = mensaje;
  el.className = `feedback ${tipo}`.trim();
}

async function apiFetch(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });

  const contentType = response.headers.get("content-type") || "";
  const data = contentType.includes("application/json") ? await response.json() : null;

  if (!response.ok) {
    const detail = (data && (data.detail || data.mensaje)) || `Error HTTP ${response.status}`;
    throw new Error(detail);
  }
  return data;
}

// ---------------------------------------------------------------------------
// Carga inicial
// ---------------------------------------------------------------------------

async function cargarProductos() {
  state.productos = await apiFetch("/productos");
  renderProductos();
}

async function cargarMesas() {
  state.mesas = await apiFetch("/mesas");
  renderSelectMesas();
  renderEstadoMesa();
}

async function inicializar() {
  try {
    await Promise.all([cargarProductos(), cargarMesas()]);
  } catch (error) {
    console.error("Error al inicializar:", error);
    const detalle = error && error.message ? ` (${error.message})` : "";
    setFeedback(
      $("global-feedback"),
      "No se pudo conectar con la API. Verifica que el servidor esté corriendo en http://localhost:8000." + detalle,
      "feedback--error"
    );
    $("menu-grid").innerHTML =
      '<p class="muted">No fue posible cargar los productos. Inicia el backend y recarga la página.</p>';
  }
}

// ---------------------------------------------------------------------------
// Render: Mesas
// ---------------------------------------------------------------------------

function renderSelectMesas() {
  const select = $("mesa-select");
  const mesas = state.mesas;

  if (!mesas.length) {
    select.innerHTML = '<option value="">No hay mesas registradas</option>';
    return;
  }

  const selected = state.mesaSeleccionadaId;
  select.innerHTML = mesas
    .map((m) => {
      const estado = m.ocupada ? "Ocupada" : "Libre";
      const sel = String(m.id_mesa) === String(selected) ? "selected" : "";
      return `<option value="${m.id_mesa}" ${sel}>Mesa ${m.id_mesa} · ${m.capacidad} personas · ${estado}</option>`;
    })
    .join("");

  if (!selected && mesas.length) {
    state.mesaSeleccionadaId = mesas[0].id_mesa;
    select.value = String(mesas[0].id_mesa);
  }
}

function obtenerMesaSeleccionada() {
  return state.mesas.find((m) => String(m.id_mesa) === String(state.mesaSeleccionadaId)) || null;
}

function renderEstadoMesa() {
  const contenedor = $("mesa-estado");
  const mesa = obtenerMesaSeleccionada();

  if (!mesa) {
    contenedor.innerHTML = '<span class="badge badge--muted">Sin mesa seleccionada</span>';
    return;
  }

  if (mesa.ocupada) {
    contenedor.innerHTML = `<span class="badge badge--busy">Mesa ${mesa.id_mesa} · Ocupada</span>`;
  } else {
    contenedor.innerHTML = `<span class="badge badge--ok">Mesa ${mesa.id_mesa} · Libre</span>`;
  }
}

// ---------------------------------------------------------------------------
// Render: Productos
// ---------------------------------------------------------------------------

function renderProductos() {
  const grid = $("menu-grid");
  const filtro = state.filtroActual;

  const productos = state.productos.filter((p) => {
    if (filtro === "todos") return true;
    return categoriaAFiltro(p.categoria) === filtro;
  });

  if (!productos.length) {
    grid.innerHTML = '<p class="muted">No hay productos en esta categoría.</p>';
    return;
  }

  grid.innerHTML = productos
    .map((p) => {
      const unidad = unidadParaProducto(p);
      const stockNum = Number(p.stock);
      const sinStock = stockNum <= 0;
      const stockBajo = !sinStock && ((unidad === "ml" && stockNum < 5000) || (unidad === "unidades" && stockNum < 5));
      const stockClase = sinStock ? "out" : stockBajo ? "low" : "";
      const stockTexto = sinStock
        ? "Agotado"
        : `Stock: ${stockNum.toLocaleString("es-CO")} ${unidad}`;

      const step = unidad === "ml" ? 100 : 1;
      const min = unidad === "ml" ? 100 : 1;
      const valorDefecto = unidad === "ml" ? 500 : 1;

      return `
        <article class="product-card" data-categoria="${categoriaAFiltro(p.categoria)}">
          <div class="product-card__top">
            <div>
              <span class="product-card__category">${etiquetaCategoria(p.categoria)}</span>
              <h3 class="product-card__name">${p.nombre}</h3>
            </div>
            <div class="product-card__price">${formatoCOP(p.precio)}</div>
          </div>
          <p class="product-card__meta">${unidad === "ml" ? "Precio por ml. Selecciona la cantidad en mililitros." : "Porción / unidad."}</p>
          <p class="product-card__stock ${stockClase}">${stockTexto}</p>
          <div class="product-card__actions">
            <input
              type="number"
              class="qty-input"
              id="qty-${p.id_producto}"
              min="${min}"
              step="${step}"
              value="${valorDefecto}"
              ${sinStock ? "disabled" : ""}
              aria-label="Cantidad de ${p.nombre}"
            />
            <button
              class="btn btn--primary btn--sm"
              type="button"
              data-action="agregar"
              data-producto-id="${p.id_producto}"
              ${sinStock ? "disabled" : ""}
            >
              Agregar a la comanda
            </button>
          </div>
        </article>
      `;
    })
    .join("");
}

// ---------------------------------------------------------------------------
// Filtros
// ---------------------------------------------------------------------------

function configurarFiltros() {
  const botones = document.querySelectorAll(".filter-btn");
  botones.forEach((btn) => {
    btn.addEventListener("click", () => {
      botones.forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      state.filtroActual = btn.dataset.filter || "todos";
      renderProductos();
    });
  });
}

// ---------------------------------------------------------------------------
// Acciones de mesa
// ---------------------------------------------------------------------------

async function ocuparMesaSeleccionada() {
  const mesa = obtenerMesaSeleccionada();
  if (!mesa) return;
  try {
    await apiFetch(`/mesas/${mesa.id_mesa}/ocupar`, { method: "POST" });
    setFeedback($("global-feedback"), `Mesa ${mesa.id_mesa} ocupada correctamente.`, "feedback--ok");
    await cargarMesas();
  } catch (error) {
    setFeedback($("global-feedback"), error.message, "feedback--error");
  }
}

async function liberarMesaSeleccionada() {
  const mesa = obtenerMesaSeleccionada();
  if (!mesa) return;

  try {
    const data = await apiFetch(`/mesas/${mesa.id_mesa}/liberar`, { method: "POST" });
    // Limpiar comanda local de esa mesa.
    state.comandas[mesa.id_mesa] = [];
    cerrarModalComanda();
    setFeedback(
      $("global-feedback"),
      `Mesa ${mesa.id_mesa} liberada. Total: ${formatoCOP(data.total)}.`,
      "feedback--ok"
    );
    await Promise.all([cargarMesas(), cargarProductos()]);
  } catch (error) {
    setFeedback($("global-feedback"), error.message, "feedback--error");
  }
}

// ---------------------------------------------------------------------------
// Comanda
// ---------------------------------------------------------------------------

function obtenerComandaActual() {
  const id = state.mesaSeleccionadaId;
  if (!id) return [];
  if (!state.comandas[id]) state.comandas[id] = [];
  return state.comandas[id];
}

function agregarAComandaLocal(producto, cantidad, subtotal) {
  const comanda = obtenerComandaActual();
  const existente = comanda.find((item) => item.id_producto === producto.id_producto);
  if (existente) {
    existente.cantidad = Number(existente.cantidad) + Number(cantidad);
    existente.subtotal = Number(existente.subtotal) + Number(subtotal);
  } else {
    comanda.push({
      id_producto: producto.id_producto,
      nombre: producto.nombre,
      cantidad: Number(cantidad),
      subtotal: Number(subtotal),
    });
  }
}

function renderComanda() {
  const mesa = obtenerMesaSeleccionada();
  const contenedor = $("comanda-items");
  const label = $("comanda-mesa-label");
  const totalEl = $("comanda-total");

  if (!mesa) {
    label.textContent = "";
    contenedor.innerHTML = '<p class="muted">Selecciona una mesa.</p>';
    totalEl.textContent = formatoCOP(0);
    return;
  }

  label.textContent = `Mesa ${mesa.id_mesa} · ${mesa.ocupada ? "Ocupada" : "Libre"}`;
  const comanda = obtenerComandaActual();

  if (!comanda.length) {
    contenedor.innerHTML = '<p class="muted">No hay productos en la comanda.</p>';
    totalEl.textContent = formatoCOP(0);
    return;
  }

  let total = 0;
  contenedor.innerHTML = comanda
    .map((item) => {
      total += Number(item.subtotal);
      return `
        <div class="comanda-item">
          <span class="comanda-item__name">${item.nombre}</span>
          <span class="comanda-item__qty">x ${Number(item.cantidad).toLocaleString("es-CO")}</span>
          <span class="comanda-item__sub">${formatoCOP(item.subtotal)}</span>
        </div>
      `;
    })
    .join("");

  totalEl.textContent = formatoCOP(total);
}

function abrirModalComanda() {
  renderComanda();
  $("modal-comanda").classList.add("is-open");
  $("modal-comanda").setAttribute("aria-hidden", "false");
}

function cerrarModalComanda() {
  $("modal-comanda").classList.remove("is-open");
  $("modal-comanda").setAttribute("aria-hidden", "true");
}

async function manejarAgregarProducto(productoId) {
  const mesa = obtenerMesaSeleccionada();
  if (!mesa) {
    setFeedback($("global-feedback"), "Selecciona una mesa primero.", "feedback--error");
    return;
  }

  const producto = state.productos.find((p) => String(p.id_producto) === String(productoId));
  if (!producto) return;

  const qtyInput = $(`qty-${productoId}`);
  const cantidad = Number(qtyInput ? qtyInput.value : 0);
  if (!Number.isFinite(cantidad) || cantidad <= 0) {
    setFeedback($("global-feedback"), "La cantidad debe ser mayor que cero.", "feedback--error");
    return;
  }

  try {
    const data = await apiFetch(`/mesas/${mesa.id_mesa}/pedidos`, {
      method: "POST",
      body: JSON.stringify({ id_producto: producto.id_producto, cantidad }),
    });

    agregarAComandaLocal(producto, data.pedido.cantidad, data.pedido.subtotal);
    setFeedback(
      $("global-feedback"),
      `Agregado: ${producto.nombre} (${cantidad}).`,
      "feedback--ok"
    );

    // Refrescar productos (stock) y mesas (por si cambió estado visualmente).
    await Promise.all([cargarProductos(), cargarMesas()]);
    renderComanda();
  } catch (error) {
    setFeedback($("global-feedback"), error.message, "feedback--error");
  }
}

// ---------------------------------------------------------------------------
// Reservas
// ---------------------------------------------------------------------------

function abrirModalReserva(reserva) {
  const texto = [
    `¡Reserva registrada, ${reserva.nombre}!`,
    "",
    `Fecha: ${reserva.fecha}`,
    `Hora: ${reserva.hora}`,
    `Personas: ${reserva.personas}`,
    `Teléfono: ${reserva.telefono}`,
    reserva.notas ? `Notas: ${reserva.notas}` : null,
    "",
    `Código de reserva: #${reserva.id_reserva}`,
  ]
    .filter(Boolean)
    .join("\n");

  $("reserva-confirmacion").textContent = texto;
  $("modal-reserva").classList.add("is-open");
  $("modal-reserva").setAttribute("aria-hidden", "false");
}

function cerrarModalReserva() {
  $("modal-reserva").classList.remove("is-open");
  $("modal-reserva").setAttribute("aria-hidden", "true");
}

async function manejarReservaSubmit(event) {
  event.preventDefault();
  const feedback = $("reserva-feedback");

  const payload = {
    nombre: $("reserva-nombre").value.trim(),
    telefono: $("reserva-telefono").value.trim(),
    fecha: $("reserva-fecha").value,
    hora: $("reserva-hora").value,
    personas: Number($("reserva-personas").value),
    notas: $("reserva-notas").value.trim() || null,
  };

  if (!payload.nombre || !payload.telefono || !payload.fecha || !payload.hora || !payload.personas) {
    setFeedback(feedback, "Completa todos los campos obligatorios.", "feedback--error");
    return;
  }

  try {
    const reserva = await apiFetch("/reservas", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    setFeedback(feedback, "Reserva enviada correctamente.", "feedback--ok");
    $("reserva-form").reset();
    $("reserva-personas").value = 2;
    abrirModalReserva(reserva);
  } catch (error) {
    setFeedback(feedback, error.message, "feedback--error");
  }
}

// ---------------------------------------------------------------------------
// Eventos
// ---------------------------------------------------------------------------

function configurarEventos() {
  $("mesa-select").addEventListener("change", (e) => {
    state.mesaSeleccionadaId = Number(e.target.value);
    renderEstadoMesa();
    renderComanda();
    setFeedback($("global-feedback"), "", "");
  });

  $("btn-ocupar").addEventListener("click", ocuparMesaSeleccionada);
  $("btn-liberar").addEventListener("click", liberarMesaSeleccionada);
  $("btn-ver-comanda").addEventListener("click", abrirModalComanda);

  $("modal-close").addEventListener("click", cerrarModalComanda);
  $("modal-backdrop").addEventListener("click", cerrarModalComanda);
  $("modal-seguir").addEventListener("click", cerrarModalComanda);
  $("modal-liberar").addEventListener("click", liberarMesaSeleccionada);

  $("reserva-close").addEventListener("click", cerrarModalReserva);
  $("reserva-backdrop").addEventListener("click", cerrarModalReserva);
  $("reserva-ok").addEventListener("click", cerrarModalReserva);

  $("reserva-form").addEventListener("submit", manejarReservaSubmit);

  // Delegación para botones "Agregar a la comanda".
  $("menu-grid").addEventListener("click", (e) => {
    const btn = e.target.closest("[data-action='agregar']");
    if (!btn) return;
    manejarAgregarProducto(btn.dataset.productoId);
  });

  // Cerrar modales con Escape.
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      cerrarModalComanda();
      cerrarModalReserva();
    }
  });
}

// ---------------------------------------------------------------------------
// Inicio
// ---------------------------------------------------------------------------

document.addEventListener("DOMContentLoaded", () => {
  configurarFiltros();
  configurarEventos();
  inicializar();
});
