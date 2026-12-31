const appSidebar = document.querySelector('#app-sidebar');
const sidebarToggle = document.querySelector('.sidebar-toggle');
const sidebarBackdrop = document.querySelector('.sidebar-backdrop');

const setSidebarOpen = (isOpen) => {
    appSidebar.classList.toggle('open', isOpen);
    sidebarBackdrop.hidden = !isOpen;
    sidebarToggle.setAttribute('aria-expanded', String(isOpen));
};

sidebarToggle.addEventListener('click', () => {
    setSidebarOpen(!appSidebar.classList.contains('open'));
});

sidebarBackdrop.addEventListener('click', () => setSidebarOpen(false));
