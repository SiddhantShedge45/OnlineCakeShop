const navbar = document.querySelector(".navbar");
const menuBtn = document.querySelector("#menu-btn");
const slides = document.querySelectorAll(".home .slides-container .slide");
const header = document.querySelector(".header");
const loadingSpinner = document.createElement('div');

loadingSpinner.className = 'loading';
loadingSpinner.innerHTML = '<div class="spinner"></div>'; // Add your spinner HTML here
document.body.appendChild(loadingSpinner);

let index = 0;

// Show loading spinner on page load
window.addEventListener('load', () => {
    loadingSpinner.style.display = 'none'; // Hide spinner after loading
});

// JavaScript to toggle the visibility of the navigation menu
document.addEventListener("DOMContentLoaded", function () {
    const hamburger = document.getElementById("hamburger");
    const navbar = document.querySelector(".navbar");

    hamburger.addEventListener("click", function () {
        navbar.classList.toggle("active");
    });
});

window.addEventListener("scroll", () => {
    navbar.classList.remove("active");
});

function showSlide(nextIndex) {
    slides[index].classList.remove("active");
    index = (nextIndex + slides.length) % slides.length;
    slides[index].classList.add("active");
}

function next() {
    showSlide(index + 1);
}

function prev() {
    showSlide(index - 1);
}