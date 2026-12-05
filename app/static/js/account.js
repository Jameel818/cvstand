/* The browser half of the account page (app/templates/account_settings.html).
 *
 * CVStand keeps the CV in this browser's localStorage under keys that start
 * with "cvstand:" (builder.js). The server cannot reach them, so clearing them
 * has to happen here. No reader text lives in this file: every message comes
 * from a data- attribute the template rendered through t().
 */
(function () {
  "use strict";
  var PREFIX = "cvstand:";
  var PHOTO = /^\/uploads\/[0-9a-f]{16}\.jpg$/;
  var root = document.querySelector("[data-clear-root]");
  if (!root) return;

  function ourKeys() {
    var keys = [];
    try {
      for (var i = 0; i < localStorage.length; i++) {
        var k = localStorage.key(i);
        if (k && k.indexOf(PREFIX) === 0) keys.push(k);
      }
    } catch (e) { /* storage blocked: nothing of ours can be there */ }
    return keys;
  }

  /* Every /uploads/<hash>.jpg string anywhere in this browser's saved CVs. */
  function photoLinks() {
    var found = {};
    function walk(v) {
      if (typeof v === "string") { if (PHOTO.test(v)) found[v] = true; }
      else if (v && typeof v === "object") { for (var k in v) walk(v[k]); }
    }
    ourKeys().forEach(function (k) {
      try { walk(JSON.parse(localStorage.getItem(k))); } catch (e) { /* not JSON */ }
    });
    return Object.keys(found);
  }

  function clearBrowser(status) {
    ourKeys().forEach(function (k) {
      try { localStorage.removeItem(k); } catch (e) { /* ignore */ }
    });
    if (status) {
      status.textContent = root.dataset.cleared;
      status.hidden = false;
    }
  }

  document.querySelectorAll("[data-clear-browser]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      if (!window.confirm(root.dataset.confirmClear)) return;
      clearBrowser(btn.parentNode.querySelector(".account-status"));
      btn.disabled = true;
    });
  });

  /* After a delete with the box ticked: the server is done, clear here too. */
  var now = document.querySelector("[data-clear-browser-now]");
  if (now) clearBrowser(now);

  /* Before the delete: name this browser's photos so the server can remove
     them. Only when the box is ticked; with it unticked the CVs stay and so
     must the photos they show. */
  var form = document.getElementById("delete-account-form");
  if (form) {
    form.addEventListener("submit", function () {
      form.elements.photos.value = form.elements.clear_browser.checked
        ? photoLinks().join("\n") : "";
    });
  }
})();
