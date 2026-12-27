// Start page interactions: socials, magnetic motion, navigation
(function () {
  const themeManager = window.ivTheme;
  if (themeManager && typeof themeManager.refresh === 'function') {
    themeManager.refresh();
  }

  const logoutToast = document.getElementById('logout-toast');
  if (logoutToast && logoutToast.dataset.logoutActive === '1') {
    let dismissed = false;
    let hideTimer;
    const dismissToast = () => {
      if (dismissed) return;
      dismissed = true;
      if (hideTimer) {
        clearTimeout(hideTimer);
      }
      logoutToast.setAttribute('aria-hidden', 'true');
      logoutToast.classList.remove('show');
      document.removeEventListener('keydown', handleKeyDown);
      setTimeout(() => {
        if (logoutToast && logoutToast.parentNode) {
          logoutToast.parentNode.removeChild(logoutToast);
        }
      }, 360);
    };

    const dismissButton = logoutToast.querySelector('[data-dismiss-toast]');
    if (dismissButton) {
      dismissButton.addEventListener('click', (event) => {
        event.preventDefault();
        event.stopPropagation();
        dismissToast();
      });
    }

    const handleKeyDown = (event) => {
      if (event.key === 'Escape') {
        dismissToast();
      }
    };
    document.addEventListener('keydown', handleKeyDown);

    logoutToast.setAttribute('aria-hidden', 'false');
    requestAnimationFrame(() => {
      logoutToast.classList.add('show');
      hideTimer = window.setTimeout(dismissToast, 3000);
    });
    logoutToast.dataset.logoutActive = '0';
  }

  const authToast = document.querySelector('.auth-toast.show');
  if (authToast) {
    const hideAuthToast = () => {
      authToast.classList.remove('show');
      authToast.setAttribute('aria-hidden', 'true');
      setTimeout(() => {
        if (authToast && authToast.parentNode) {
          authToast.parentNode.removeChild(authToast);
        }
      }, 360);
    };
    authToast.setAttribute('aria-hidden', 'false');
    setTimeout(hideAuthToast, 5000);
  }

  const signupPasswordInput = document.getElementById('signupPassword');
  if (signupPasswordInput) {
    const passwordField = signupPasswordInput.closest('.auth-field');
    const passwordError = passwordField ? passwordField.querySelector('[data-password-error]') : null;
    const signupForm = signupPasswordInput.form || null;
    const MIN_PASSWORD_LENGTH = 8;
    let passwordAttempted = false;

    const togglePasswordError = (shouldShow) => {
      if (!passwordError) return;
      passwordError.classList.toggle('is-visible', shouldShow);
    };

    const evaluatePassword = (forceShow = false) => {
      if (forceShow) {
        passwordAttempted = true;
      }

      const valueLength = signupPasswordInput.value.trim().length;
      const isValid = valueLength >= MIN_PASSWORD_LENGTH;

      if (passwordAttempted) {
        togglePasswordError(!isValid);
      }

      signupPasswordInput.setCustomValidity(isValid ? '' : ' ');
      return isValid;
    };

    signupPasswordInput.addEventListener('input', () => {
      if (!passwordAttempted) {
        signupPasswordInput.setCustomValidity('');
        return;
      }

      const isValid = signupPasswordInput.value.trim().length >= MIN_PASSWORD_LENGTH;
      togglePasswordError(!isValid);
      signupPasswordInput.setCustomValidity(isValid ? '' : ' ');
    });

    signupPasswordInput.addEventListener('blur', () => {
      if (signupPasswordInput.value.trim().length === 0) {
        togglePasswordError(false);
        signupPasswordInput.setCustomValidity('');
        return;
      }

      passwordAttempted = true;
      evaluatePassword(true);
    });

    if (signupForm) {
      signupForm.addEventListener('submit', (event) => {
        const isValid = evaluatePassword(true);
        if (!isValid) {
          event.preventDefault();
          if (typeof event.stopImmediatePropagation === 'function') {
            event.stopImmediatePropagation();
          }
          signupPasswordInput.focus({ preventScroll: true });
        }
      }, true);
    }
  }

  // Detect demo mode on arrival (e.g. landing?demo=1) and add a body class so UI elements
  // like the Dashboard button can be hidden while in demo mode.
  try {
    const params = new URLSearchParams(window.location.search);
    if (params.get('demo') === '1') {
      document.body.classList.add('demo-mode');
    }
  } catch (e) {
    // ignore in browsers without URLSearchParams (very old)
  }

  if (typeof window.ivRefreshGooButtons === 'function') {
    window.ivRefreshGooButtons();
  }

  const particleCanvas = document.querySelector('.falling-particles');
  const particleContext = particleCanvas && particleCanvas.getContext('2d');
  if (particleContext) {
    const reducedMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const particles = [];
    const hues = [8, 38, 155, 198, 252, 315];
    let canvasWidth = 0;
    let canvasHeight = 0;
    let frameId = null;
    let previousFrame = 0;

    const resizeCanvas = () => {
      const pixelRatio = Math.min(window.devicePixelRatio || 1, 1.5);
      canvasWidth = window.innerWidth;
      canvasHeight = window.innerHeight;
      particleCanvas.width = Math.round(canvasWidth * pixelRatio);
      particleCanvas.height = Math.round(canvasHeight * pixelRatio);
      particleContext.setTransform(pixelRatio, 0, 0, pixelRatio, 0, 0);
      particles.length = 0;

      const count = Math.max(96, Math.min(192, Math.round((canvasWidth * canvasHeight) / 8000)));
      for (let i = 0; i < count; i += 1) {
        const hue = hues[i % hues.length];
        const x = Math.random() * canvasWidth;
        const y = Math.random() * canvasHeight;
        const radius = 0.85 + Math.random() * 0.25;
        const speed = 18 + Math.random() * 14;
        const angle = (Math.random() - 0.5) * 1.05;
        const opacity = 0.8 + Math.random() * 0.18;
        particles.push({
          x, y, radius,
          velocityX: Math.sin(angle) * speed,
          velocityY: Math.cos(angle) * speed,
          darkFill: `hsla(${hue}, 95%, 65%, ${opacity})`,
          lightFill: `hsla(${hue}, 95%, 34%, ${opacity})`,
        });
      }
    };

    const drawParticles = (timestamp) => {
      if (document.hidden) {
        frameId = null;
        return;
      }

      const elapsed = previousFrame ? Math.min((timestamp - previousFrame) / 1000, 0.05) : 0;
      previousFrame = timestamp;
      particleContext.clearRect(0, 0, canvasWidth, canvasHeight);
      const dark = document.body.classList.contains('theme-dark');

      particles.forEach((particle) => {
        if (!reducedMotion) {
          particle.y += particle.velocityY * elapsed;
          particle.x += particle.velocityX * elapsed;
          if (particle.y > canvasHeight + particle.radius) {
            particle.y = -particle.radius;
            particle.x = Math.random() * canvasWidth;
          }
          if (particle.x < -particle.radius) particle.x = canvasWidth + particle.radius;
          if (particle.x > canvasWidth + particle.radius) particle.x = -particle.radius;
        }

        particleContext.beginPath();
        particleContext.fillStyle = dark ? particle.darkFill : particle.lightFill;
        particleContext.arc(particle.x, particle.y, particle.radius, 0, Math.PI * 2);
        particleContext.fill();
      });

      if (!reducedMotion) frameId = window.requestAnimationFrame(drawParticles);
    };

    const syncParticles = () => {
      if (document.hidden || particleCanvas.getClientRects().length === 0) {
        if (frameId !== null) window.cancelAnimationFrame(frameId);
        frameId = null;
        return;
      }
      if (reducedMotion) {
        drawParticles(0);
      } else if (frameId === null) {
        previousFrame = 0;
        frameId = window.requestAnimationFrame(drawParticles);
      }
    };

    resizeCanvas();
    syncParticles();
    window.addEventListener('resize', () => {
      resizeCanvas();
      syncParticles();
    }, { passive: true });
    document.addEventListener('visibilitychange', syncParticles);
    if (reducedMotion) document.addEventListener('iv-theme-change', syncParticles);
    new ResizeObserver(syncParticles).observe(particleCanvas);
  }

})();
