/**
 * Burzum Beer — Frontend fullstack
 * Cliente: catálogo sin stock, carrito-ticket, envío de pedido y reservas.
 * Personal: mesero (cola, mesas, comandas, reservas) y admin (+inventario, usuarios).
 */

const API_BASE = "/api";
const TOKEN_KEY = "burzum_token";
const CART_KEY = "burzum_carrito";

const state = {
  token: localStorage.getItem(TOKEN_KEY) || null,
  usuario: null,
  productos: [],
  mesas: [],
  stock: [],
  carrito: cargarCarrito(),
  filtroActual: "todos",
  mesaSeleccionadaId: null,
  comandasLocales: {},
  tabPersonal: "cola",
  rechazoReservaId: null,
  codigoConsulta: null,
  tipoConsulta: null,
};

// ---------------------------------------------------------------------------
// Utilidades
// ---------------------------------------------------------------------------

function $(id) { return document.getElementById(id); }

function escapeHtml(valor) {
  return String(valor ?? "").replace(/[&<>"']/g, (c) => (
    { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]
  ));
}

function formatoCOP(valor) {
  return `$${Number(valor || 0).toLocaleString("es-CO", {
    minimumFractionDigits: 2, maximumFractionDigits: 2,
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
  if (c.includes("cerveza")) return "Cerveza artesanal";
  if (c.includes("comida")) return "Comida";
  if (c.includes("promo")) return "Promo";
  return categoria || "Producto";
}

function unidadParaProducto(producto) {
  return categoriaAFiltro(producto.categoria) === "cervezas" ? "ml" : "unidades";
}

function etiquetaEstado(estado) {
  return {
    pendiente: "Pendiente", en_preparacion: "En preparación",
    entregado: "Entregado", cancelado: "Cancelado",
    aceptada: "Aceptada", rechazada: "Rechazada",
    libre: "Libre", ocupada: "Ocupada",
  }[estado] || estado;
}

function badgeEstado(estado) {
  return `<span class="estado-badge estado-badge--${escapeHtml(estado)}">${escapeHtml(etiquetaEstado(estado))}</span>`;
}

function setFeedback(el, mensaje, tipo = "") {
  if (!el) return;
  el.textContent = mensaje;
  el.className = `feedback ${tipo}`.trim();
}


function setButtonBusy(btn, busy, label) {
  if (!btn) return;
  if (busy) {
    btn.dataset.originalLabel = btn.textContent;
    if (label) btn.textContent = label;
    btn.classList.add("is-loading");
    btn.disabled = true;
  } else {
    btn.classList.remove("is-loading");
    btn.disabled = false;
    if (btn.dataset.originalLabel) btn.textContent = btn.dataset.originalLabel;
  }
}
function toast(mensaje, tipo = "") {
  const contenedor = $("toasts");
  const el = document.createElement("div");
  el.className = `toast ${tipo ? `toast--${tipo}` : ""}`.trim();
  el.textContent = mensaje;
  contenedor.appendChild(el);
  setTimeout(() => el.remove(), 5200);
}

function abrirModal(id) {
  const el = $(id);
  if (!el) return;
  el.classList.add("is-open");
  el.setAttribute("aria-hidden", "false");
  document.body.classList.add("modal-open");
}

function cerrarModal(id) {
  const el = $(id);
  if (!el) return;
  el.classList.remove("is-open");
  el.setAttribute("aria-hidden", "true");
  if (!document.querySelector(".modal.is-open")) {
    document.body.classList.remove("modal-open");
  }
}

function mostrarConfirmacion(titulo, texto, consulta = null) {
  $("confirmacion-title").textContent = titulo;
  $("confirmacion-texto").textContent = texto;
  state.codigoConsulta = consulta ? consulta.codigo : null;
  state.tipoConsulta = consulta ? consulta.tipo : null;
  $("btn-consultar-estado").hidden = !state.codigoConsulta;
  abrirModal("modal-confirmacion");
}

async function apiFetch(path, options = {}) {
  const headers = { ...(options.headers || {}) };
  if (state.token) headers["Authorization"] = `Bearer ${state.token}`;
  if (options.body) headers["Content-Type"] = "application/json";

  const response = await fetch(`${API_BASE}${path}`, { ...options, headers });
  const contentType = response.headers.get("content-type") || "";
  const data = contentType.includes("application/json") ? await response.json() : null;

  if (!response.ok) {
    if (state.token && response.status === 401 && !path.startsWith("/auth/")) {
      cerrarSesionLocal();
      toast("Tu sesión expiró. Vuelve a ingresar.", "error");
    }
    let detalle = `Error HTTP ${response.status}`;
    if (data && typeof data.detail === "string") detalle = data.detail;
    else if (data && Array.isArray(data.detail)) {
      detalle = data.detail.map((e) => e.msg || "Dato inválido").join(" · ");
    }
    throw new Error(detalle);
  }
  return data;
}

// ---------------------------------------------------------------------------
// Carrito local del cliente
// ---------------------------------------------------------------------------

function cargarCarrito() {
  try {
    const guardado = JSON.parse(localStorage.getItem(CART_KEY) || "{}");
    return guardado && typeof guardado === "object" ? guardado : {};
  } catch { return {}; }
}

function guardarCarrito() {
  localStorage.setItem(CART_KEY, JSON.stringify(state.carrito));
}

function agregarAlCarrito(idProducto, cantidad) {
  const key = String(idProducto);
  state.carrito[key] = Number(state.carrito[key] || 0) + Number(cantidad);
  guardarCarrito();
  renderCarrito();
}

function cambiarCantidadCarrito(idProducto, delta) {
  const key = String(idProducto);
  const nuevo = Number(state.carrito[key] || 0) + delta;
  if (nuevo <= 0) delete state.carrito[key];
  else state.carrito[key] = nuevo;
  guardarCarrito();
  renderCarrito();
}

function vaciarCarrito() {
  state.carrito = {};
  guardarCarrito();
  setFeedback($("carrito-feedback"), "");
  renderCarrito();
}

function itemsCarrito() {
  return Object.entries(state.carrito)
    .map(([id, cantidad]) => {
      const producto = state.productos.find((p) => String(p.id_producto) === String(id));
      return producto ? { producto, cantidad: Number(cantidad) } : null;
    })
    .filter(Boolean);
}

function renderCarrito() {
  const items = itemsCarrito();
  const totalUnidades = items.reduce((acc, i) => acc + i.cantidad, 0);
  const contador = $("carrito-contador");
  if (contador.textContent !== String(totalUnidades)) {
    contador.textContent = totalUnidades;
    contador.classList.remove("bump");
    void contador.offsetWidth;
    contador.classList.add("bump");
  } else {
    contador.textContent = totalUnidades;
  }

  const contenedor = $("carrito-items");
  if (!items.length) {
    contenedor.innerHTML = '<p class="muted">Tu carrito está vacío. Agrega productos de la carta.</p>';
    $("carrito-total").textContent = formatoCOP(0);
    return;
  }

  let total = 0;
  contenedor.innerHTML = items.map(({ producto, cantidad }) => {
    const subtotal = Number(producto.precio) * cantidad;
    total += subtotal;
    return `
      <div class="pedido-chip">
        <strong>${escapeHtml(producto.nombre)}</strong>
        <em> × ${cantidad.toLocaleString("es-CO")} ${unidadParaProducto(producto)}</em>
        — ${formatoCOP(subtotal)}
        <button class="btn btn--sm btn--ghost" type="button" data-carrito-cambiar="${producto.id_producto}" data-delta="-1" aria-label="Quitar una unidad">−</button>
        <button class="btn btn--sm btn--ghost" type="button" data-carrito-cambiar="${producto.id_producto}" data-delta="1" aria-label="Agregar una unidad">+</button>
      </div>`;
  }).join("");
  $("carrito-total").textContent = formatoCOP(total);
}

// ---------------------------------------------------------------------------
// Autenticación y roles
// ---------------------------------------------------------------------------

function cerrarSesionLocal() {
  state.token = null;
  state.usuario = null;
  localStorage.removeItem(TOKEN_KEY);
  aplicarRol();
}

async function cargarSesion() {
  if (!state.token) return;
  try {
    state.usuario = await apiFetch("/auth/me");
  } catch {
    cerrarSesionLocal();
  }
}

async function iniciarSesion(username, password) {
  try {
    const data = await apiFetch("/auth/login", {
      method: "POST",
      body: JSON.stringify({ username, password }),
    });
    state.token = data.token;
    localStorage.setItem(TOKEN_KEY, data.token);
    state.usuario = data.usuario;
    setFeedback($("login-feedback"), "");
    $("login-form").reset();
    cerrarModal("modal-login");
    aplicarRol();
    await cargarDatosPersonal();
    toast(`Bienvenido, ${data.usuario.username} (${etiquetaEstado(data.usuario.rol)}).`, "ok");
  } catch (error) {
    setFeedback($("login-feedback"), error.message, "feedback--error");
  }
}

async function cerrarSesion() {
  try { await apiFetch("/auth/logout", { method: "POST" }); } catch { /* sesión ya inválida */ }
  cerrarSesionLocal();
  toast("Sesión cerrada. Ahora estás en la vista de cliente.", "ok");
}

function aplicarRol() {
  const staff = Boolean(state.usuario);
  const esAdmin = staff && state.usuario.rol === "admin";

  $("nav-publica").hidden = staff;
  $("sesion-bar").hidden = !staff;
  $("panel-personal").hidden = !staff;
  document.querySelectorAll("[data-publico]").forEach((el) => { el.hidden = staff; });
  $("hero-reservar").hidden = staff;
  document.querySelectorAll('[data-rol="admin"]').forEach((el) => { el.hidden = !esAdmin; });

  if (staff) {
    $("sesion-usuario").textContent = `${state.usuario.username} · ${esAdmin ? "Administrador" : "Mesero"}`;
    $("staff-kicker").textContent = esAdmin ? "Control total · Administrador" : "Operación de sala · Mesero";
    $("staff-subtitle").textContent = esAdmin
      ? "Pedidos, mesas, comandas, reservas, inventario y cuentas del personal."
      : "Toma pedidos y comandas, habilita mesas y aprueba o rechaza reservas.";
    if (!esAdmin && ["inventario", "usuarios"].includes(state.tabPersonal)) {
      seleccionarTab("cola");
    }
  }
  renderProductos();
  renderCarrito();
}

// ---------------------------------------------------------------------------
// Carga inicial y catálogo
// ---------------------------------------------------------------------------

async function cargarProductos() {
  state.productos = await apiFetch("/productos");
  renderProductos();
  renderCarrito();
  renderSelectComanda();
}

async function cargarMesas() {
  state.mesas = await apiFetch("/mesas");
  if (!state.mesaSeleccionadaId && state.mesas.length) {
    state.mesaSeleccionadaId = state.mesas[0].id_mesa;
  }
  renderSelectMesas();
  renderMesasGrid();
  renderComandaBox();
  renderSelectComanda();
}

function renderProductos() {
  const grid = $("menu-grid");
  const filtro = state.filtroActual;
  const productos = state.productos.filter((p) =>
    filtro === "todos" || categoriaAFiltro(p.categoria) === filtro
  );

  if (!productos.length) {
    grid.innerHTML = '<p class="muted">No hay productos en esta sección de la carta.</p>';
    return;
  }

  const esCliente = !state.usuario;
  grid.innerHTML = productos.map((p) => {
    const unidad = unidadParaProducto(p);
    const step = unidad === "ml" ? 100 : 1;
    const valorDefecto = unidad === "ml" ? 500 : 1;
    return `
      <article class="product-card" data-categoria="${escapeHtml(categoriaAFiltro(p.categoria))}">
        <div class="product-card__top">
          <div>
            <span class="product-card__category">${escapeHtml(etiquetaCategoria(p.categoria))}</span>
            <h3 class="product-card__name">${escapeHtml(p.nombre)}</h3>
          </div>
          <div class="product-card__price">${formatoCOP(p.precio)}</div>
        </div>
        <p class="product-card__meta">${unidad === "ml" ? "Precio por ml · se sirve a la medida." : "Porción / unidad."}</p>
        ${esCliente ? `
          <div class="product-card__actions">
            <input type="number" class="qty-input" id="qty-${p.id_producto}"
              min="${step}" step="${step}" value="${valorDefecto}"
              aria-label="Cantidad de ${escapeHtml(p.nombre)}" />
            <button class="btn btn--primary btn--sm" type="button"
              data-action="agregar-carrito" data-producto-id="${p.id_producto}">
              Agregar al carrito
            </button>
          </div>` : ""}
      </article>`;
  }).join("");
  revelarContenedor(grid);
}

function configurarFiltros() {
  const botones = document.querySelectorAll(".filter-btn");
  botones.forEach((btn) => btn.addEventListener("click", () => {
    botones.forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
    state.filtroActual = btn.dataset.filter || "todos";
    renderProductos();
  }));
}

// ---------------------------------------------------------------------------
// Selectores de mesas (cliente y personal)
// ---------------------------------------------------------------------------

function renderSelectMesas() {
  const libres = state.mesas.filter((m) => !m.ocupada);
  const opciones = libres.map((m) =>
    `<option value="${m.id_mesa}">Mesa ${m.id_mesa} · ${m.capacidad} personas</option>`
  ).join("");
  $("reserva-mesa").innerHTML = '<option value="">Cualquier mesa disponible</option>' + opciones;
  $("pedido-mesa").innerHTML = '<option value="">Sin mesa asignada</option>' + opciones;
}

function mesaSeleccionada() {
  return state.mesas.find((m) => String(m.id_mesa) === String(state.mesaSeleccionadaId)) || null;
}

// ---------------------------------------------------------------------------
// Flujo del cliente: carrito → pedido
// ---------------------------------------------------------------------------

async function enviarPedidoCliente() {
  const items = itemsCarrito().map(({ producto, cantidad }) => ({
    id_producto: producto.id_producto,
    cantidad,
  }));
  if (!items.length) {
    setFeedback($("carrito-feedback"), "Agrega al menos un producto a tu carrito.", "feedback--error");
    return;
  }
  const btn = $("btn-enviar-pedido");
  const mesa = $("pedido-mesa").value;
  const payload = {
    items,
    nombre_cliente: $("pedido-nombre").value.trim() || null,
    id_mesa: mesa ? Number(mesa) : null,
    notas: $("pedido-notas").value.trim() || null,
  };
  try {
    setButtonBusy(btn, true);
    const pedido = await apiFetch("/pedidos-cliente", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    vaciarCarrito();
    $("pedido-nombre").value = "";
    $("pedido-notas").value = "";
    cerrarModal("modal-carrito");
    toast(`Pedido ${pedido.codigo} enviado a la barra.`, "ok");
    mostrarConfirmacion(
      "Pedido enviado",
      `Código: ${pedido.codigo}\nTotal: ${formatoCOP(pedido.total)}\nEstado: Pendiente · la barra lo está revisando.`,
      { codigo: pedido.codigo, tipo: "pedido" }
    );
  } catch (error) {
    setFeedback($("carrito-feedback"), error.message, "feedback--error");
    toast(error.message, "error");
  } finally {
    setButtonBusy(btn, false);
  }
}

// ---------------------------------------------------------------------------
// Flujo del cliente: reservas
// ---------------------------------------------------------------------------

async function enviarReserva(event) {
  event.preventDefault();
  const feedback = $("reserva-feedback");
  const mesa = $("reserva-mesa").value;
  const payload = {
    nombre: $("reserva-nombre").value.trim(),
    telefono: $("reserva-telefono").value.trim(),
    fecha: $("reserva-fecha").value,
    hora: $("reserva-hora").value,
    personas: Number($("reserva-personas").value),
    notas: $("reserva-notas").value.trim() || null,
    id_mesa: mesa ? Number(mesa) : null,
  };
  if (!payload.nombre || !payload.telefono || !payload.fecha || !payload.hora || !payload.personas) {
    setFeedback(feedback, "Completa todos los campos obligatorios.", "feedback--error");
    return;
  }
  try {
    const reserva = await apiFetch("/reservas", { method: "POST", body: JSON.stringify(payload) });
    $("reserva-form").reset();
    $("reserva-personas").value = 2;
    setFeedback(feedback, "Solicitud enviada.", "feedback--ok");
    toast(`Reserva ${reserva.codigo} enviada.`, "ok");
    mostrarConfirmacion(
      "Solicitud de reserva",
      `Código: ${reserva.codigo}\n${reserva.nombre} · ${reserva.fecha} ${reserva.hora} · ${reserva.personas} personas\nEstado: Pendiente de aprobación del local.`,
      { codigo: reserva.codigo, tipo: "reserva" }
    );
  } catch (error) {
    setFeedback(feedback, error.message, "feedback--error");
    toast(error.message, "error");
  }
}

async function consultarEstado() {
  if (!state.codigoConsulta) return;
  const ruta = state.tipoConsulta === "reserva"
    ? `/reservas/${encodeURIComponent(state.codigoConsulta)}`
    : `/pedidos-cliente/${encodeURIComponent(state.codigoConsulta)}`;
  try {
    const data = await apiFetch(ruta);
    const extra = data.motivo_rechazo ? `\nMotivo: ${data.motivo_rechazo}` : "";
    $("confirmacion-texto").textContent =
      `Código: ${data.codigo}\nEstado actual: ${etiquetaEstado(data.estado)}${extra}`;
  } catch (error) {
    toast(error.message, "error");
  }
}

// ---------------------------------------------------------------------------
// Personal: carga de datos
// ---------------------------------------------------------------------------

async function cargarDatosPersonal() {
  if (!state.usuario) return;
  try {
    await Promise.all([cargarStock(), cargarMesas()]);
    await Promise.all([
      cargarPedidosCliente(), cargarReservasAdmin(), cargarInventario(), cargarUsuarios(),
    ]);
  } catch (error) {
    toast(error.message, "error");
  }
}

async function cargarStock() {
  if (!state.usuario) return;
  state.stock = await apiFetch("/stock");
  renderStockCola();
  renderInventario();
}

function stockDe(idProducto) {
  const item = state.stock.find((p) => String(p.id_producto) === String(idProducto));
  if (!item) return "—";
  const unidad = categoriaAFiltro(item.categoria) === "cervezas" ? " ml" : " ud.";
  return `${Number(item.stock).toLocaleString("es-CO")}${unidad}`;
}

function renderStockCola() {
  $("stock-cola").innerHTML = state.stock.map((p) =>
    `<span class="stock-pill">${escapeHtml(p.nombre)}: <strong>${stockDe(p.id_producto)}</strong></span>`
  ).join("");
}

async function cargarPedidosCliente() {
  if (!state.usuario) return;
  const pedidos = await apiFetch("/pedidos-cliente");
  renderPedidosCliente(pedidos);
}

function renderPedidosCliente(pedidos) {
  const contenedor = $("lista-pedidos-cliente");
  if (!pedidos.length) {
    contenedor.innerHTML = '<p class="muted">No hay pedidos de clientes en la cola.</p>';
    return;
  }
  contenedor.innerHTML = pedidos.map((p) => {
    const items = p.items.map((i) =>
      `<span class="pedido-chip">${escapeHtml(i.nombre_producto)} × ${i.cantidad.toLocaleString("es-CO")} <em>(stock: ${stockDe(i.id_producto)})</em></span>`
    ).join("");
    let acciones = "";
    if (p.estado === "pendiente") {
      acciones = `<button class="btn btn--sm btn--primary" data-pedido-estado="${p.id_pedido_cliente}" data-estado="en_preparacion" type="button">Preparar</button>
                  <button class="btn btn--sm btn--danger" data-pedido-estado="${p.id_pedido_cliente}" data-estado="cancelado" type="button">Cancelar</button>`;
    } else if (p.estado === "en_preparacion") {
      acciones = `<button class="btn btn--sm btn--primary" data-pedido-estado="${p.id_pedido_cliente}" data-estado="entregado" type="button">Entregar</button>
                  <button class="btn btn--sm btn--danger" data-pedido-estado="${p.id_pedido_cliente}" data-estado="cancelado" type="button">Cancelar</button>`;
    }
    return `
      <div class="pedido-card">
        <div class="pedido-card__header">
          <strong>${escapeHtml(p.codigo)}</strong>
          ${badgeEstado(p.estado)}
        </div>
        <div class="pedido-card__meta">
          ${escapeHtml(p.nombre_cliente || "Cliente en barra")}
          ${p.id_mesa ? `· Mesa ${p.id_mesa}` : ""}
          ${p.notas ? `· ${escapeHtml(p.notas)}` : ""}
        </div>
        <div class="pedido-card__items">${items}</div>
        <div class="pedido-card__meta">Total: ${formatoCOP(p.total)}</div>
        ${acciones ? `<div class="action-row">${acciones}</div>` : ""}
      </div>`;
  }).join("");
  revelarContenedor(contenedor);
}

async function cambiarEstadoPedido(id, estado) {
  try {
    await apiFetch(`/pedidos-cliente/${id}/estado`, {
      method: "PATCH",
      body: JSON.stringify({ estado }),
    });
    toast(`Pedido actualizado a «${etiquetaEstado(estado)}».`, "ok");
    await Promise.all([cargarPedidosCliente(), cargarStock()]);
  } catch (error) {
    toast(error.message, "error");
  }
}

// ---------------------------------------------------------------------------
// Personal: mesas y comandas
// ---------------------------------------------------------------------------

function renderMesasGrid() {
  const grid = $("mesas-grid");
  grid.innerHTML = state.mesas.map((m) => {
    const seleccionada = String(m.id_mesa) === String(state.mesaSeleccionadaId) ? " seleccionada" : "";
    return `
      <div class="mesa-card${seleccionada}" data-mesa-seleccionar="${m.id_mesa}">
        <div class="mesa-card__top">
          <h4>Mesa ${m.id_mesa}</h4>
          ${badgeEstado(m.ocupada ? "ocupada" : "libre")}
        </div>
        <p class="pedido-card__meta">${m.capacidad} personas</p>
        <div class="mesa-card__actions">
          ${m.ocupada
            ? `<button class="btn btn--sm btn--primary" data-mesa-comanda="${m.id_mesa}" type="button">Comanda</button>
               <button class="btn btn--sm btn--danger" data-mesa-liberar="${m.id_mesa}" type="button">Liberar</button>`
            : `<button class="btn btn--sm btn--primary" data-mesa-ocupar="${m.id_mesa}" type="button">Ocupar</button>`}
        </div>
      </div>`;
  }).join("");
  renderComandaBox();
  revelarContenedor(grid);
}

function obtenerComandaLocal() {
  const id = state.mesaSeleccionadaId;
  if (!id) return [];
  if (!state.comandasLocales[id]) state.comandasLocales[id] = [];
  return state.comandasLocales[id];
}

function agregarAComandaLocal(producto, cantidad, subtotal) {
  const comanda = obtenerComandaLocal();
  const existente = comanda.find((i) => i.id_producto === producto.id_producto);
  if (existente) {
    existente.cantidad += Number(cantidad);
    existente.subtotal += Number(subtotal);
  } else {
    comanda.push({
      id_producto: producto.id_producto,
      nombre: producto.nombre,
      cantidad: Number(cantidad),
      subtotal: Number(subtotal),
    });
  }
}

function renderComandaBox() {
  const mesa = mesaSeleccionada();
  $("comanda-mesa-titulo").textContent = mesa ? `Mesa ${mesa.id_mesa}` : "—";
  const comanda = mesa ? obtenerComandaLocal() : [];
  const total = comanda.reduce((acc, i) => acc + Number(i.subtotal), 0);
  $("comanda-items").innerHTML = comanda.length
    ? comanda.map((i) => `<div class="pedido-chip">${escapeHtml(i.nombre)} × ${i.cantidad.toLocaleString("es-CO")} — ${formatoCOP(i.subtotal)}</div>`).join("")
    : '<p class="muted">Sin consumos registrados en esta sesión.</p>';
  $("comanda-total").textContent = formatoCOP(total);
  $("btn-agregar-comanda").disabled = !mesa || !mesa.ocupada;
  $("btn-liberar-mesa").disabled = !mesa || !mesa.ocupada;
}

function renderSelectComanda() {
  $("comanda-producto").innerHTML = state.productos.map((p) =>
    `<option value="${p.id_producto}">${escapeHtml(p.nombre)} · ${formatoCOP(p.precio)} / ${unidadParaProducto(p)}</option>`
  ).join("");
}

function abrirModalComandaMesa() {
  const mesa = mesaSeleccionada();
  if (!mesa || !mesa.ocupada) {
    toast("Primero ocupa una mesa.", "error");
    return;
  }
  setFeedback($("comanda-feedback"), "");
  actualizarCantidadPorProducto();
  abrirModal("modal-comanda-mesa");
}

function actualizarCantidadPorProducto() {
  const producto = state.productos.find((p) => String(p.id_producto) === String($("comanda-producto").value));
  $("comanda-cantidad").value = producto && unidadParaProducto(producto) === "ml" ? "500" : "1";
}

async function confirmarComandaMesa() {
  const mesa = mesaSeleccionada();
  if (!mesa) return;
  const idProducto = Number($("comanda-producto").value);
  const cantidad = Number($("comanda-cantidad").value);
  if (!Number.isFinite(cantidad) || cantidad <= 0) {
    setFeedback($("comanda-feedback"), "La cantidad debe ser mayor que cero.", "feedback--error");
    return;
  }
  const producto = state.productos.find((p) => p.id_producto === idProducto);
  const btn = $("btn-confirmar-comanda");
  try {
    setButtonBusy(btn, true);
    const data = await apiFetch(`/mesas/${mesa.id_mesa}/pedidos`, {
      method: "POST",
      body: JSON.stringify({ id_producto: idProducto, cantidad }),
    });
    agregarAComandaLocal(producto, data.pedido.cantidad, data.pedido.subtotal);
    cerrarModal("modal-comanda-mesa");
    toast(`Consumo agregado a la mesa ${mesa.id_mesa}.`, "ok");
    await Promise.all([cargarMesas(), cargarStock()]);
  } catch (error) {
    setFeedback($("comanda-feedback"), error.message, "feedback--error");
    toast(error.message, "error");
  } finally {
    setButtonBusy(btn, false);
  }
}

async function ocuparMesa(id) {
  try {
    await apiFetch(`/mesas/${id}/ocupar`, { method: "POST" });
    state.mesaSeleccionadaId = id;
    toast(`Mesa ${id} ocupada.`, "ok");
    await cargarMesas();
  } catch (error) { toast(error.message, "error"); }
}

async function liberarMesa(id) {
  try {
    const data = await apiFetch(`/mesas/${id}/liberar`, { method: "POST" });
    state.comandasLocales[id] = [];
    toast(`${data.mensaje}`, "ok");
    await Promise.all([cargarMesas(), cargarStock()]);
  } catch (error) { toast(error.message, "error"); }
}

// ---------------------------------------------------------------------------
// Personal: reservas
// ---------------------------------------------------------------------------

async function cargarReservasAdmin() {
  if (!state.usuario) return;
  const estado = $("filtro-estado-reserva").value;
  const query = estado ? `?estado=${encodeURIComponent(estado)}` : "";
  const reservas = await apiFetch(`/reservas${query}`);
  renderReservasAdmin(reservas);
}

function renderReservasAdmin(reservas) {
  const contenedor = $("lista-reservas");
  if (!reservas.length) {
    contenedor.innerHTML = '<p class="muted">No hay reservas con ese filtro.</p>';
    return;
  }
  contenedor.innerHTML = reservas.map((r) => {
    const acciones = r.estado === "pendiente"
      ? `<div class="action-row">
           <button class="btn btn--sm btn--primary" data-reserva-aprobar="${r.id_reserva}" type="button">Aprobar</button>
           <button class="btn btn--sm btn--danger" data-reserva-rechazar="${r.id_reserva}" type="button">Rechazar</button>
         </div>`
      : "";
    return `
      <div class="reserva-card">
        <div class="reserva-card__header">
          <strong>${escapeHtml(r.codigo || `#${r.id_reserva}`)} · ${escapeHtml(r.nombre)}</strong>
          ${badgeEstado(r.estado)}
        </div>
        <div class="reserva-card__meta">
          ${escapeHtml(r.fecha)} ${escapeHtml(r.hora)} · ${r.personas} personas
          ${r.id_mesa ? `· Mesa ${r.id_mesa}` : "· Sin mesa específica"}
          ${r.notas ? `<br>Notas: ${escapeHtml(r.notas)}` : ""}
          ${r.motivo_rechazo ? `<br>Motivo de rechazo: ${escapeHtml(r.motivo_rechazo)}` : ""}
        </div>
        ${acciones}
      </div>`;
  }).join("");
  revelarContenedor(contenedor);
}

async function cambiarEstadoReserva(id, estado, motivo = null) {
  try {
    await apiFetch(`/reservas/${id}/estado`, {
      method: "PATCH",
      body: JSON.stringify({ estado, motivo }),
    });
    toast(`Reserva ${estado === "aceptada" ? "aprobada" : "rechazada"}.`, "ok");
    await cargarReservasAdmin();
  } catch (error) { toast(error.message, "error"); }
}

// ---------------------------------------------------------------------------
// Admin: inventario y usuarios
// ---------------------------------------------------------------------------

function renderInventario() {
  const cuerpo = $("inventario-body");
  if (!cuerpo) return;
  cuerpo.innerHTML = state.stock.map((p) => `
    <tr>
      <td>${escapeHtml(p.nombre)}</td>
      <td>${escapeHtml(etiquetaCategoria(p.categoria))}</td>
      <td><strong>${stockDe(p.id_producto)}</strong></td>
      <td>
        <input type="number" min="1" step="1" value="10" id="repo-${p.id_producto}" aria-label="Reponer ${escapeHtml(p.nombre)}" />
        <button class="btn btn--sm btn--primary" data-reponer="${p.id_producto}" type="button">Reponer</button>
      </td>
    </tr>`).join("");
}

async function reponerStock(idProducto) {
  const cantidad = Number($(`repo-${idProducto}`).value);
  if (!Number.isFinite(cantidad) || cantidad <= 0) {
    toast("La cantidad a reponer debe ser mayor que cero.", "error");
    return;
  }
  try {
    const producto = await apiFetch(`/productos/${idProducto}/reponer`, {
      method: "POST",
      body: JSON.stringify({ cantidad }),
    });
    toast(`${producto.nombre}: nuevo stock ${stockDe(idProducto)}.`, "ok");
    await Promise.all([cargarStock(), cargarPedidosCliente()]);
  } catch (error) { toast(error.message, "error"); }
}

async function cargarUsuarios() {
  if (!state.usuario || state.usuario.rol !== "admin") return;
  const usuarios = await apiFetch("/auth/usuarios");
  $("usuarios-body").innerHTML = usuarios.map((u) => `
    <tr>
      <td>${escapeHtml(u.username)}</td>
      <td>${escapeHtml(etiquetaEstado(u.rol))}</td>
      <td>${u.activo ? "Activo" : "Inactivo"}</td>
    </tr>`).join("");
}

async function crearUsuario(event) {
  event.preventDefault();
  try {
    const usuario = await apiFetch("/auth/usuarios", {
      method: "POST",
      body: JSON.stringify({
        username: $("usuario-nuevo").value.trim(),
        password: $("usuario-clave").value,
        rol: $("usuario-rol").value,
      }),
    });
    $("usuario-form").reset();
    toast(`Cuenta '${usuario.username}' creada.`, "ok");
    await cargarUsuarios();
  } catch (error) { toast(error.message, "error"); }
}

// ---------------------------------------------------------------------------
// Pestañas del personal
// ---------------------------------------------------------------------------

function seleccionarTab(nombre) {
  state.tabPersonal = nombre;
  document.querySelectorAll(".staff-tab").forEach((t) =>
    t.classList.toggle("active", t.dataset.tab === nombre)
  );
  document.querySelectorAll(".staff-panel").forEach((p) => {
    p.hidden = p.dataset.panel !== nombre;
  });
}

function configurarPestanas() {
  document.querySelectorAll(".staff-tab").forEach((tab) =>
    tab.addEventListener("click", () => seleccionarTab(tab.dataset.tab))
  );
  $("filtro-estado-reserva").addEventListener("change", cargarReservasAdmin);
}

// ---------------------------------------------------------------------------
// Eventos
// ---------------------------------------------------------------------------

function configurarEventos() {
  // Modales
  document.querySelectorAll("[data-cerrar]").forEach((el) =>
    el.addEventListener("click", () => cerrarModal(el.dataset.cerrar))
  );
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") document.querySelectorAll(".modal.is-open").forEach((m) => cerrarModal(m.id));
  });

  // Login / logout
  $("btn-login").addEventListener("click", () => {
    setFeedback($("login-feedback"), "");
    abrirModal("modal-login");
    const nav = $("nav-publica"); const toggle = $("nav-toggle");
    if (nav) nav.classList.remove("is-open");
    if (toggle) toggle.setAttribute("aria-expanded", "false");
  });
  $("btn-logout").addEventListener("click", cerrarSesion);
  $("login-form").addEventListener("submit", (e) => {
    e.preventDefault();
    iniciarSesion($("login-usuario").value.trim(), $("login-clave").value);
  });

  // Menú y carrito
  $("menu-grid").addEventListener("click", (e) => {
    const btn = e.target.closest("[data-action='agregar-carrito']");
    if (!btn) return;
    const id = btn.dataset.productoId;
    const input = $(`qty-${id}`);
    const cantidad = Number(input ? input.value : 0);
    if (!Number.isFinite(cantidad) || cantidad <= 0) {
      toast("La cantidad debe ser mayor que cero.", "error");
      return;
    }
    agregarAlCarrito(id, cantidad);
    toast("Producto agregado al carrito.", "ok");
  });
  $("btn-abrir-carrito").addEventListener("click", () => {
    renderCarrito();
    abrirModal("modal-carrito");
    const nav = $("nav-publica"); const toggle = $("nav-toggle");
    if (nav) nav.classList.remove("is-open");
    if (toggle) toggle.setAttribute("aria-expanded", "false");
  });
  $("btn-vaciar-carrito").addEventListener("click", vaciarCarrito);
  $("btn-enviar-pedido").addEventListener("click", enviarPedidoCliente);
  $("carrito-items").addEventListener("click", (e) => {
    const btn = e.target.closest("[data-carrito-cambiar]");
    if (btn) cambiarCantidadCarrito(btn.dataset.carritoCambiar, Number(btn.dataset.delta));
  });

  // Reservas y confirmación
  $("reserva-form").addEventListener("submit", enviarReserva);
  $("btn-consultar-estado").addEventListener("click", consultarEstado);

  // Cola de pedidos
  $("btn-refrescar-cola").addEventListener("click", () =>
    Promise.all([cargarPedidosCliente(), cargarStock()]).catch((e) => toast(e.message, "error"))
  );
  $("lista-pedidos-cliente").addEventListener("click", (e) => {
    const btn = e.target.closest("[data-pedido-estado]");
    if (btn) cambiarEstadoPedido(Number(btn.dataset.pedidoEstado), btn.dataset.estado);
  });

  // Mesas y comandas
  $("btn-refrescar-mesas").addEventListener("click", () => cargarMesas().catch((e) => toast(e.message, "error")));
  $("mesas-grid").addEventListener("click", (e) => {
    const ocupar = e.target.closest("[data-mesa-ocupar]");
    const liberar = e.target.closest("[data-mesa-liberar]");
    const comanda = e.target.closest("[data-mesa-comanda]");
    if (ocupar) { ocuparMesa(Number(ocupar.dataset.mesaOcupar)); return; }
    if (liberar) { liberarMesa(Number(liberar.dataset.mesaLiberar)); return; }
    if (comanda) {
      state.mesaSeleccionadaId = Number(comanda.dataset.mesaComanda);
      renderMesasGrid();
      abrirModalComandaMesa();
      return;
    }
    const card = e.target.closest("[data-mesa-seleccionar]");
    if (card) {
      state.mesaSeleccionadaId = Number(card.dataset.mesaSeleccionar);
      renderMesasGrid();
    }
  });
  $("btn-agregar-comanda").addEventListener("click", abrirModalComandaMesa);
  $("btn-liberar-mesa").addEventListener("click", () => {
    if (state.mesaSeleccionadaId) liberarMesa(state.mesaSeleccionadaId);
  });
  $("comanda-producto").addEventListener("change", actualizarCantidadPorProducto);
  $("btn-confirmar-comanda").addEventListener("click", confirmarComandaMesa);

  // Reservas del personal
  $("btn-refrescar-reservas").addEventListener("click", () => cargarReservasAdmin().catch((e) => toast(e.message, "error")));
  $("lista-reservas").addEventListener("click", (e) => {
    const aprobar = e.target.closest("[data-reserva-aprobar]");
    const rechazar = e.target.closest("[data-reserva-rechazar]");
    if (aprobar) cambiarEstadoReserva(Number(aprobar.dataset.reservaAprobar), "aceptada");
    if (rechazar) {
      state.rechazoReservaId = Number(rechazar.dataset.reservaRechazar);
      $("rechazo-motivo").value = "";
      abrirModal("modal-rechazo");
    }
  });
  $("btn-confirmar-rechazo").addEventListener("click", () => {
    if (state.rechazoReservaId) {
      cambiarEstadoReserva(state.rechazoReservaId, "rechazada", $("rechazo-motivo").value.trim() || null);
    }
    cerrarModal("modal-rechazo");
  });

  // Inventario y usuarios (admin)
  $("btn-refrescar-inventario").addEventListener("click", () => cargarStock().catch((e) => toast(e.message, "error")));
  $("inventario-body").addEventListener("click", (e) => {
    const btn = e.target.closest("[data-reponer]");
    if (btn) reponerStock(Number(btn.dataset.reponer));
  });
  $("usuario-form").addEventListener("submit", crearUsuario);
}



// ---------------------------------------------------------------------------
// UI / Motion: reveal, scrollspy, progress, mobile nav
// ---------------------------------------------------------------------------

function configurarUI() {
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  const toggle = $("nav-toggle");
  const nav = $("nav-publica");
  if (toggle && nav) {
    toggle.addEventListener("click", () => {
      const open = nav.classList.toggle("is-open");
      toggle.setAttribute("aria-expanded", String(open));
    });
    nav.querySelectorAll("a[href^='#']").forEach((a) => {
      a.addEventListener("click", () => {
        nav.classList.remove("is-open");
        toggle.setAttribute("aria-expanded", "false");
      });
    });
  }

  const bar = $("scroll-progress");
  const onScroll = () => {
    const h = document.documentElement;
    const max = h.scrollHeight - h.clientHeight;
    const pct = max > 0 ? (h.scrollTop / max) * 100 : 0;
    if (bar) bar.style.width = pct + "%";
  };
  window.addEventListener("scroll", onScroll, { passive: true });
  onScroll();

  const links = Array.from(document.querySelectorAll(".nav-link[data-nav]"));
  const sections = links.map((l) => document.getElementById(l.dataset.nav)).filter(Boolean);
  if (links.length && sections.length) {
    const spy = () => {
      let current = "";
      const offset = 140;
      sections.forEach((sec) => {
        const r = sec.getBoundingClientRect();
        if (r.top <= offset && r.bottom > offset) current = sec.id;
      });
      links.forEach((l) => l.classList.toggle("is-active", l.dataset.nav === current));
    };
    window.addEventListener("scroll", spy, { passive: true });
    spy();
  }

  const revealEls = document.querySelectorAll(".reveal");
  if (reduce) {
    revealEls.forEach((el) => el.classList.add("is-visible"));
  } else if ("IntersectionObserver" in window) {
    const io = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add("is-visible");
          io.unobserve(entry.target);
        }
      });
    }, { threshold: 0.12, rootMargin: "0px 0px -40px 0px" });
    revealEls.forEach((el) => io.observe(el));
  } else {
    revealEls.forEach((el) => el.classList.add("is-visible"));
  }
}

function revelarContenedor(contenedor) {
  if (!contenedor) return;
  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  contenedor.classList.add("reveal-stagger");
  requestAnimationFrame(() => contenedor.classList.add("is-visible"));
}
// ---------------------------------------------------------------------------
// Inicio
// ---------------------------------------------------------------------------

async function inicializar() {
  try {
    await cargarSesion();
    await Promise.all([cargarProductos(), cargarMesas()]);
    aplicarRol();
    if (state.usuario) await cargarDatosPersonal();
  } catch (error) {
    console.error("Error al inicializar:", error);
    setFeedback($("reserva-feedback"), "No se pudo conectar con la API de Burzum Beer.", "feedback--error");
    $("menu-grid").innerHTML = '<p class="muted">No fue posible cargar la carta. Verifica la conexión con el servidor y recarga la página.</p>';
  }
}

document.addEventListener("DOMContentLoaded", () => {
  configurarUI();
  configurarFiltros();
  configurarPestanas();
  configurarEventos();
  inicializar();
});
