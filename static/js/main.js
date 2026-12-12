document.addEventListener("DOMContentLoaded", function () {
  // 1. Highlight the current page in the navbar
  var path = window.location.pathname;
  document.querySelectorAll(".navbar-nav .nav-link[href]").forEach(function (link) {
    var href = link.getAttribute("href");
    if (href === "/" ? path === "/" : path.startsWith(href) && href !== "#") {
      link.classList.add("active");
    }
  });

  // 2. Bootstrap client-side form validation
  document.querySelectorAll(".needs-validation").forEach(function (form) {
    form.addEventListener("submit", function (event) {
      if (!form.checkValidity()) {
        event.preventDefault();
        event.stopPropagation();
      }
      form.classList.add("was-validated");
    });
  });

  // 3. Auto-hide success alerts after 6 seconds
  document.querySelectorAll(".alert-success").forEach(function (alertBox) {
    setTimeout(function () {
      if (window.bootstrap) { bootstrap.Alert.getOrCreateInstance(alertBox).close(); }
    }, 6000);
  });
});
