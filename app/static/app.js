// Carga las reseñas desde la API y las filtra por estrellas sin recargar la página.
const contenedor = document.getElementById("resenas");
const filtro = document.getElementById("filtro-estrellas");
const total = document.getElementById("total-resenas");

function estrellas(n) {
  return "★".repeat(n) + "☆".repeat(5 - n);
}

function tarjeta(r) {
  const div = document.createElement("div");
  div.className = "resena";
  const cabecera = document.createElement("div");
  const icono = document.createElement("span");
  icono.className = "estrellas";
  icono.setAttribute("aria-label", `${r.estrellas} de 5`);
  icono.textContent = estrellas(r.estrellas || 0);
  const titulo = document.createElement("strong");
  titulo.textContent = ` ${r.titulo || ""}`;
  const fecha = document.createElement("small");
  fecha.textContent = ` · ${r.fecha || ""}`;
  cabecera.append(icono, titulo, fecha);
  const texto = document.createElement("p");
  texto.textContent = r.texto || "";
  div.append(cabecera, texto);
  return div;
}

async function cargar() {
  try {
    const respuesta = await fetch(`/api/resenas?min_estrellas=${filtro.value}`);
    if (!respuesta.ok) throw new Error(respuesta.status);
    const datos = await respuesta.json();
    total.textContent = `(${datos.total})`;
    contenedor.replaceChildren(...datos.resenas.map(tarjeta));
    if (!datos.total) contenedor.innerHTML = '<p class="suave">No hay reseñas con ese mínimo de estrellas.</p>';
  } catch (error) {
    contenedor.innerHTML = '<p class="suave">No se pudieron cargar las reseñas.</p>';
  }
}

filtro.addEventListener("change", cargar);
cargar();
