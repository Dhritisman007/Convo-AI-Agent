// Persist and apply the user's theme preference.
const root = document.body;
const themeToggle = document.getElementById("theme-toggle");
const yearNode = document.getElementById("year");
const scrollIndicator = document.getElementById("scroll-indicator");
const revealItems = document.querySelectorAll(".reveal");
const savedTheme = localStorage.getItem("theme");

if (savedTheme === "light") {
  root.classList.add("light-theme");
}

const syncThemeToggle = () => {
  themeToggle.setAttribute(
    "aria-pressed",
    root.classList.contains("light-theme") ? "true" : "false"
  );
};

syncThemeToggle();

themeToggle.addEventListener("click", () => {
  root.classList.toggle("light-theme");
  const nextTheme = root.classList.contains("light-theme") ? "light" : "dark";
  localStorage.setItem("theme", nextTheme);
  syncThemeToggle();
});

// Keep the footer year fresh without editing the markup each year.
yearNode.textContent = new Date().getFullYear();

// Animate section reveals as they enter the viewport.
const observer = new IntersectionObserver(
  (entries) => {
    entries.forEach((entry) => {
      if (entry.isIntersecting) {
        entry.target.classList.add("visible");
        observer.unobserve(entry.target);
      }
    });
  },
  { threshold: 0.15 }
);

revealItems.forEach((item) => observer.observe(item));

// Update the progress bar to reflect scroll depth.
const updateProgress = () => {
  const scrollTop = window.scrollY;
  const height = document.documentElement.scrollHeight - window.innerHeight;
  const progress = height > 0 ? (scrollTop / height) * 100 : 0;
  scrollIndicator.style.width = `${progress}%`;
};

window.addEventListener("scroll", updateProgress, { passive: true });
window.addEventListener("load", updateProgress);

// Prevent the demo form from navigating away in the static browser version.
document.querySelector(".contact-form").addEventListener("submit", (event) => {
  event.preventDefault();
  const button = event.currentTarget.querySelector("button");
  const originalLabel = button.textContent;

  button.textContent = "Message Ready";
  button.disabled = true;

  setTimeout(() => {
    button.textContent = originalLabel;
    button.disabled = false;
    event.currentTarget.reset();
  }, 1500);
});
