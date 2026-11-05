document.addEventListener('DOMContentLoaded', () => {
  const footerSections = document.querySelectorAll('.site-footer .footer-accordion');
  if (!footerSections.length) return;

  const desktopLayout = window.matchMedia('(min-width: 768px)');
  const syncFooterSections = () => {
    footerSections.forEach(section => {
      section.open = desktopLayout.matches;
    });
  };

  syncFooterSections();
  desktopLayout.addEventListener('change', syncFooterSections);
});
