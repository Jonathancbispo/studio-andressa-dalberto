const WHATSAPP_NUMBER = "5511986375224";

// 25 Real Portfolio Photos from Studio Andressa D'Alberto
const GALLERY_ITEMS = [
  { id: 17, src: "assets/galeria/unha-17.jpg", title: "Alongamento Almond Perolado & Francesinha", tag: "Clássicas & Francesinha", cats: ["alongamento", "classica"] },
  { id: 23, src: "assets/galeria/unha-23.jpg", title: "Almond Rosa Magnético & Arabescos em Ouro", tag: "Alongamento & Nail Art", cats: ["alongamento", "nailart", "magnetico"] },
  { id: 10, src: "assets/galeria/unha-10.jpg", title: "Efeito Magnético Bronze & Dourado", tag: "Efeito Magnético", cats: ["esmalte", "magnetico"] },
  { id: 14, src: "assets/galeria/unha-14.jpg", title: "Alongamento Bailarina Baby Boomer Glow", tag: "Clássicas & Francesinha", cats: ["alongamento", "classica"] },
  { id: 21, src: "assets/galeria/unha-21.jpg", title: "Stiletto Marmorizado & Serpente Dourada 3D", tag: "Nail Art Exclusiva", cats: ["alongamento", "nailart"] },
  { id: 19, src: "assets/galeria/unha-19.jpg", title: "Francesinha Clássica em Gel Impecável", tag: "Clássicas & Francesinha", cats: ["esmalte", "classica"] },
  { id: 3,  src: "assets/galeria/unha-03.jpg", title: "Stiletto Lilás Magnético & Filete Dourado", tag: "Alongamento & Nail Art", cats: ["alongamento", "nailart", "magnetico"] },
  { id: 18, src: "assets/galeria/unha-18.jpg", title: "Baby Boomer Delicada com Estrela Dourada", tag: "Clássicas & Nail Art", cats: ["esmalte", "classica", "nailart"] },
  { id: 15, src: "assets/galeria/unha-15.jpg", title: "Pedicure com Esmaltação em Gel Cintilante", tag: "Pedicure em Gel", cats: ["pedicure"] },
  { id: 20, src: "assets/galeria/unha-20.jpg", title: "Banho de Gel Rosa Quartzo Magnético", tag: "Efeito Magnético", cats: ["esmalte", "magnetico"] },
  { id: 8,  src: "assets/galeria/unha-08.jpg", title: "Stiletto Vinho Magnético & Astro Dourado", tag: "Alongamento & Nail Art", cats: ["alongamento", "nailart", "magnetico"] },
  { id: 25, src: "assets/galeria/unha-25.jpg", title: "Francesinha com Glitter Prata Delicado", tag: "Clássicas & Francesinha", cats: ["esmalte", "classica", "magnetico"] },
  { id: 9,  src: "assets/galeria/unha-09.jpg", title: "Bailarina Tortoiseshell Print & Francesinha", tag: "Alongamento & Nail Art", cats: ["alongamento", "nailart"] },
  { id: 24, src: "assets/galeria/unha-24.jpg", title: "Quadrada Perolada Acabamento Seda", tag: "Clássicas & Francesinha", cats: ["alongamento", "classica"] },
  { id: 4,  src: "assets/galeria/unha-04.jpg", title: "Stiletto Menta Magnético & Detalhes em Ouro", tag: "Alongamento & Nail Art", cats: ["alongamento", "nailart", "magnetico"] },
  { id: 1,  src: "assets/galeria/unha-01.jpg", title: "Esmaltação em Gel Milky White & Coração", tag: "Esmaltação & Banho de Gel", cats: ["esmalte", "nailart"] },
  { id: 6,  src: "assets/galeria/unha-06.jpg", title: "Alongamento Stiletto Aura Red & Pedraria", tag: "Alongamento & Nail Art", cats: ["alongamento", "nailart"] },
  { id: 5,  src: "assets/galeria/unha-05.jpg", title: "Almond Cristal Efeito Olho de Gato", tag: "Efeito Magnético", cats: ["alongamento", "magnetico"] },
  { id: 12, src: "assets/galeria/unha-12.jpg", title: "Banho de Gel Verde Esmeralda Magnético", tag: "Efeito Magnético", cats: ["esmalte", "magnetico"] },
  { id: 7,  src: "assets/galeria/unha-07.jpg", title: "Alongamento Stiletto Cromado Prata 3D", tag: "Alongamento & Nail Art", cats: ["alongamento", "nailart"] },
  { id: 11, src: "assets/galeria/unha-11.jpg", title: "Almond Verde Oliva & Folha de Ouro", tag: "Esmaltação & Nail Art", cats: ["alongamento", "nailart"] },
  { id: 13, src: "assets/galeria/unha-13.jpg", title: "Azul Royal Intenso com Folha de Ouro", tag: "Esmaltação & Nail Art", cats: ["esmalte", "nailart"] },
  { id: 2,  src: "assets/galeria/unha-02.jpg", title: "Esmaltação em Gel Terracota Brilho Espelhado", tag: "Esmaltação & Banho de Gel", cats: ["esmalte"] },
  { id: 16, src: "assets/galeria/unha-16.jpg", title: "Manicure em Gel Nude Rosado Natural Glow", tag: "Esmaltação & Banho de Gel", cats: ["esmalte", "classica"] },
  { id: 22, src: "assets/galeria/unha-22.jpg", title: "Stiletto Metalizado Verde Textura 3D", tag: "Alongamento & Nail Art", cats: ["alongamento", "nailart", "magnetico"] }
];

function buildWhatsAppUrl(message) {
  return `https://wa.me/${WHATSAPP_NUMBER}?text=${encodeURIComponent(message)}`;
}

function bookService(serviceName, price) {
  const msg = `Olá Andressa! ✨ Vim pelo site do Studio Andressa D'Alberto e gostaria de agendar um horário para:\n\n💅 *${serviceName}* (${price})\n\nQuais horários você tem disponíveis?`;
  window.open(buildWhatsAppUrl(msg), "_blank", "noopener");
}

// Render Gallery
function renderGallery(filter = "all") {
  const grid = document.getElementById("galleryGrid");
  if (!grid) return;

  const filtered = filter === "all"
    ? GALLERY_ITEMS
    : GALLERY_ITEMS.filter(item => item.cats.includes(filter));

  grid.innerHTML = filtered.map(item => `
    <div class="gallery-item" onclick="openLightbox('${item.src}', '${item.title.replace(/'/g, "\\'")}', '${item.tag}')">
      <img src="${item.src}" alt="${item.title} - Studio Andressa D'Alberto" loading="lazy" />
      <div class="gallery-overlay">
        <span class="gallery-tag">${item.tag}</span>
        <h4 class="gallery-caption">${item.title}</h4>
      </div>
    </div>
  `).join("");
}

// Filter Buttons
function setupGalleryFilters() {
  const buttons = document.querySelectorAll(".filter-btn");
  buttons.forEach(btn => {
    btn.addEventListener("click", () => {
      buttons.forEach(b => b.classList.remove("active"));
      btn.classList.add("active");
      renderGallery(btn.dataset.filter);
    });
  });
}

// Interactive Service & Add-ons Estimator
function setupEstimator() {
  const mainSelect = document.getElementById("mainServiceSelect");
  const addonRows = document.querySelectorAll(".addon-row");
  const totalEl = document.getElementById("estimatorTotal");
  const sendBtn = document.getElementById("estimatorBookBtn");

  function calculateTotal() {
    if (!mainSelect || !totalEl) return;
    const baseOption = mainSelect.options[mainSelect.selectedIndex];
    const basePrice = parseFloat(baseOption.dataset.price || "0");
    const baseName = baseOption.text;

    let addonsTotal = 0;
    const selectedAddons = [];

    addonRows.forEach(row => {
      if (row.classList.contains("selected")) {
        const p = parseFloat(row.dataset.price || "0");
        addonsTotal += p;
        selectedAddons.push(`${row.dataset.name} (R$ ${p.toFixed(2).replace(".", ",")})`);
      }
    });

    const finalTotal = basePrice + addonsTotal;
    totalEl.textContent = `R$ ${finalTotal.toFixed(2).replace(".", ",")}`;

    if (sendBtn) {
      sendBtn.onclick = () => {
        let msg = `Olá Andressa! ✨ Vim pelo site do Studio e montei meu atendimento:\n\n💅 *Procedimento Principal:* ${baseName}`;
        if (selectedAddons.length > 0) {
          msg += `\n➕ *Serviços Adicionais:* ${selectedAddons.join(", ")}`;
        }
        msg += `\n💰 *Valor Estimado:* R$ ${finalTotal.toFixed(2).replace(".", ",")}\n\nGostaria de verificar a disponibilidade de agenda!`;
        window.open(buildWhatsAppUrl(msg), "_blank", "noopener");
      };
    }
  }

  if (mainSelect) {
    mainSelect.addEventListener("change", calculateTotal);
  }

  addonRows.forEach(row => {
    row.addEventListener("click", () => {
      row.classList.toggle("selected");
      const check = row.querySelector(".addon-check");
      if (check) {
        check.textContent = row.classList.contains("selected") ? "✓" : "";
      }
      calculateTotal();
    });
  });

  calculateTotal();
}

// Lightbox Modal for Gallery & Google Review Screenshots
function openLightbox(imgSrc, title, subtitle) {
  const modal = document.getElementById("lightboxModal");
  const modalImg = document.getElementById("lightboxImg");
  const modalTitle = document.getElementById("lightboxTitle");
  const modalSub = document.getElementById("lightboxSub");
  const modalWaBtn = document.getElementById("lightboxWaBtn");

  if (!modal || !modalImg) return;
  modalImg.src = imgSrc;
  modalTitle.textContent = title || "Studio Andressa D'Alberto";
  modalSub.textContent = subtitle || "";

  if (modalWaBtn) {
    const msg = `Olá Andressa! ✨ Vi no seu site a referência "${title}" e gostaria de agendar um horário!`;
    modalWaBtn.href = buildWhatsAppUrl(msg);
  }

  modal.classList.add("open");
}

function closeLightbox() {
  const modal = document.getElementById("lightboxModal");
  if (modal) modal.classList.remove("open");
}



// Mobile Menu
function setupMobileMenu() {
  const btn = document.getElementById("mobileMenuBtn");
  const nav = document.getElementById("navLinks");
  if (!btn || !nav) return;

  btn.addEventListener("click", () => {
    nav.classList.toggle("open");
  });

  nav.querySelectorAll("a").forEach(link => {
    link.addEventListener("click", () => nav.classList.remove("open"));
  });
}

document.addEventListener("DOMContentLoaded", () => {
  renderGallery("all");
  setupGalleryFilters();
  setupEstimator();
  setupMobileMenu();

  const modal = document.getElementById("lightboxModal");
  if (modal) {
    modal.addEventListener("click", e => {
      if (e.target === modal) closeLightbox();
    });
  }
});
