/* =========================================================================
   BOOTSTRAP — wires the modules a page includes. Each step is isolated so one
   failing module can never leave the page blank, and modules a page does not
   load (inner pages skip the ring, mock and intro) are simply skipped.
   ========================================================================= */
(function (Eventora) {
  'use strict';

  function safely(name, fn) {
    try { fn(); }
    catch (err) { console.warn('[EvAtlas] ' + name + ' failed to initialise:', err); }
  }

  function start(name, method) {
    var mod = Eventora[name];
    if (mod && typeof mod[method] === 'function') safely(name, function () { mod[method](); });
  }

  function boot() {
    start('starfield', 'init');
    start('mock',      'init');
    start('eventCards', 'mount');   // before sections: deep links need the final page height
    start('eventFilters', 'init');
    start('exploreCarousel', 'init');
    start('eventDetail', 'init');     // after the carousel: it grows from its posters
    start('sections',  'init');
    start('myRegistrations', 'init');
    start('authPages', 'init');
    start('profile', 'init');
    start('hostDashboard', 'init');
    start('hostPage', 'init');
    start('admin', 'init');
    start('intro',     'run');
  }

  // Published events and the signed-in person's bookings live on the server:
  // fetch them (briefly) before the pages render. Offline, pages still render.
  var booted = false;
  function once() {
    if (booted) return;
    booted = true;
    boot();
    // a late server answer (slow first load) re-renders the public sections
    if (Eventora.hosting && Eventora.hosting.onPublicChange) {
      Eventora.hosting.onPublicChange(function () {
        start('eventCards', 'mount');
        start('eventFilters', 'refresh');
        start('exploreCarousel', 'refresh');
      });
    }
  }
  // Navigation is usable before events and bookings finish loading.
  start('carousel', 'init');
  if (!Eventora.layout || !Eventora.layout.state.ready) {
    start('nav', 'init');
    start('accountNav', 'init');
    start('layout', 'init');
  }

  // Account pages load their own data after checking the session.
  if (document.body.hasAttribute('data-account-page')) {
    once();
    return;
  }

  // The phone homepage can show the built-in catalogue while requests finish.
  // Section links still wait for their final content height before scrolling.
  var phoneHome = Eventora.sections && Eventora.viewport.mode() === 'phone' &&
    (!location.hash || location.hash === '#top');
  if (phoneHome) once();

  var jobs = [];
  if (Eventora.hosting && Eventora.hosting.loadPublic) jobs.push(Eventora.hosting.loadPublic(2500));
  if (Eventora.registrations && Eventora.registrations.sync) jobs.push(Eventora.registrations.sync());
  if (phoneHome) return;
  Promise.race([Promise.all(jobs), new Promise(function (r) { setTimeout(r, 3000); })]).then(once, once);
})(window.Eventora);
