document.addEventListener("DOMContentLoaded", () => {
    // =====================================
    // 1. DROPDOWNS
    // =====================================

    const dropdowns = document.querySelectorAll(".dropdown");

    function closeDropdown(dropdown) {
        dropdown.classList.remove("open");

        const button = dropdown.querySelector(".dropdown-toggle");
        button?.setAttribute("aria-expanded", "false");
    }

    dropdowns.forEach((dropdown) => {
        const button = dropdown.querySelector(".dropdown-toggle");

        if (!button) return;

        button.addEventListener("click", (event) => {
            event.stopPropagation();

            const shouldOpen = !dropdown.classList.contains("open");

            dropdowns.forEach(closeDropdown);

            if (shouldOpen) {
                dropdown.classList.add("open");
                button.setAttribute("aria-expanded", "true");
            }
        });
    });

    // Close dropdowns when clicking outside
    document.addEventListener("click", (event) => {
        dropdowns.forEach((dropdown) => {
            if (!dropdown.contains(event.target)) {
                closeDropdown(dropdown);
            }
        });
    });

    // Close dropdowns with Escape key
    document.addEventListener("keydown", (event) => {
        if (event.key === "Escape") {
            dropdowns.forEach(closeDropdown);
        }
    });


    // =====================================
    // 2. HOMEPAGE CATEGORY FILTERING
    // (Header search bar submits directly to Django /search/)
    // =====================================

    const productCards = document.querySelectorAll("#productGrid .product-card");
    const noProducts = document.getElementById("noProducts");
    const categoryButtons = document.querySelectorAll(".category-filter");

    let selectedCategory = "all";

    function filterHomeByCategory() {
        if (productCards.length === 0) return;

        let visibleCount = 0;

        productCards.forEach((card) => {
            const productCategory = card.dataset.category || "";
            const isVisible =
                selectedCategory === "all" ||
                productCategory === selectedCategory;

            card.style.display = isVisible ? "" : "none";

            if (isVisible) {
                visibleCount++;
            }
        });

        if (noProducts) {
            noProducts.hidden = visibleCount > 0;
        }
    }

    categoryButtons.forEach((button) => {
        button.addEventListener("click", () => {
            categoryButtons.forEach((categoryButton) => {
                categoryButton.classList.remove("active");
            });

            button.classList.add("active");
            selectedCategory = button.dataset.category || "all";

            filterHomeByCategory();
        });
    });


    // =====================================
    // 3. HERO BANNER SLIDER
    // =====================================

    const slides = document.querySelectorAll(".hero-slide");
    const dots = document.querySelectorAll(".slider-dot");

    const previousButton = document.getElementById("prevSlide");
    const nextButton = document.getElementById("nextSlide");

    let currentSlide = 0;
    let slideTimer = null;

    function showSlide(index) {
        if (slides.length === 0) return;

        currentSlide = (index + slides.length) % slides.length;

        slides.forEach((slide, slideIndex) => {
            slide.classList.toggle("active", slideIndex === currentSlide);
        });

        dots.forEach((dot, dotIndex) => {
            dot.classList.toggle("active", dotIndex === currentSlide);
        });
    }

    function startSlider() {
        clearInterval(slideTimer);

        if (slides.length > 1) {
            slideTimer = setInterval(() => {
                showSlide(currentSlide + 1);
            }, 4000);
        }
    }

    previousButton?.addEventListener("click", () => {
        showSlide(currentSlide - 1);
        startSlider();
    });

    nextButton?.addEventListener("click", () => {
        showSlide(currentSlide + 1);
        startSlider();
    });

    dots.forEach((dot) => {
        dot.addEventListener("click", () => {
            const slideIndex = Number(dot.dataset.slide);

            if (!Number.isInteger(slideIndex)) return;

            showSlide(slideIndex);
            startSlider();
        });
    });

    // Initialize slider
    showSlide(0);
    startSlider();


    // =====================================
    // 4. HERO BANNER SHOP BUTTONS
    // =====================================

    const shopButtons = document.querySelectorAll("[data-shop]");

    shopButtons.forEach((button) => {
        button.addEventListener("click", () => {
            const categoryName = (button.dataset.shop || "").toLowerCase();

            const matchingCategory = Array.from(categoryButtons).find(
                (categoryButton) =>
                    categoryButton.textContent
                        .trim()
                        .toLowerCase()
                        .includes(categoryName)
            );

            if (matchingCategory) {
                matchingCategory.click();

                document.querySelector(".product-section")
                    ?.scrollIntoView({ behavior: "smooth" });
            }
        });
    });


    // =====================================
    // 5. TOAST AUTO-DISMISS & PASSWORD TOGGLES
    // =====================================

    document.querySelectorAll(".qc-toast").forEach((toast) => {
        const dismiss = () => {
            toast.classList.add("hiding");
            setTimeout(() => toast.remove(), 250);
        };

        toast.querySelector(".qc-toast-close")?.addEventListener("click", dismiss);
        setTimeout(dismiss, 4000);
    });

    document.querySelectorAll("[data-toggle-password]").forEach((button) => {
        button.addEventListener("click", () => {
            const target = document.getElementById(button.dataset.togglePassword);
            if (!target) return;

            const isHidden = target.type === "password";
            target.type = isHidden ? "text" : "password";
            button.textContent = isHidden ? "Hide" : "Show";
        });
    });
});

// =====================================
// 6. FLOATING AI SHOPPING ASSISTANT
// =====================================

const assistantToggle = document.getElementById("qcAssistantToggle");
const assistantPanel = document.getElementById("qcAssistantPanel");
const assistantClose = document.getElementById("qcAssistantClose");
const assistantForm = document.getElementById("qcAssistantForm");
const assistantInput = document.getElementById("qcAssistantInput");
const assistantSend = document.getElementById("qcAssistantSend");
const assistantMessages = document.getElementById("qcAssistantMessages");

const assistantHistory = [];

function getCookie(name) {
    const cookies = document.cookie ? document.cookie.split(";") : [];
    for (const rawCookie of cookies) {
        const cookie = rawCookie.trim();
        if (cookie.startsWith(`${name}=`)) {
            return decodeURIComponent(cookie.slice(name.length + 1));
        }
    }
    return "";
}

function appendAssistantMessage(text, sender) {
    if (!assistantMessages) return;
    const bubble = document.createElement("div");
    bubble.className = `qc-assistant-msg ${sender}`;
    bubble.textContent = text;
    assistantMessages.appendChild(bubble);
    assistantMessages.scrollTop = assistantMessages.scrollHeight;
}

function setAssistantOpen(isOpen) {
    if (!assistantPanel || !assistantToggle) return;
    assistantPanel.hidden = !isOpen;
    assistantToggle.setAttribute("aria-expanded", String(isOpen));
    if (isOpen) {
        assistantInput?.focus();
    }
}

assistantToggle?.addEventListener("click", () => {
    setAssistantOpen(Boolean(assistantPanel?.hidden));
});

assistantClose?.addEventListener("click", () => {
    setAssistantOpen(false);
});

assistantForm?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const message = assistantInput?.value.trim() || "";
    if (!message || !assistantSend) return;

    appendAssistantMessage(message, "user");
    assistantInput.value = "";
    assistantSend.disabled = true;

    const thinkingBubble = document.createElement("div");
    thinkingBubble.className = "qc-assistant-msg bot";
    thinkingBubble.textContent = "Thinking...";
    assistantMessages?.appendChild(thinkingBubble);
    if (assistantMessages) {
        assistantMessages.scrollTop = assistantMessages.scrollHeight;
    }

    try {
        const response = await fetch("/ai-assistant/", {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "X-CSRFToken": getCookie("csrftoken"),
            },
            body: JSON.stringify({
                message,
                history: assistantHistory.slice(-6),
            }),
        });

        const data = await response.json();
        thinkingBubble.remove();

        if (!response.ok || !data.reply) {
            appendAssistantMessage(
                data.error || "Sorry, I couldn't answer that right now.",
                "bot"
            );
            return;
        }

        appendAssistantMessage(data.reply, "bot");
        assistantHistory.push({ role: "user", content: message });
        assistantHistory.push({ role: "assistant", content: data.reply });
    } catch (error) {
        thinkingBubble.remove();
        appendAssistantMessage(
            "Network error while reaching the assistant. Please try again.",
            "bot"
        );
    } finally {
        assistantSend.disabled = false;
        assistantInput?.focus();
    }
});