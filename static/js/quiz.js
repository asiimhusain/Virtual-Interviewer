// Quiz page logic - prepares questions, handles submission, and reports score.
;(function () {
  let quizState = null
  let currentQuestionIndex = 0
  const answersSelected = []
  let isLocked = false
  let quizStartedAt = null
  let questionTimerId = null
  let questionTimeRemaining = 0
  let onTimerExpired = null
  let submitButtonEl = null
  let retakeButtonEl = null
  let resultContainerEl = null
  let timerContainerEl = null

  const getQuestionDurationSeconds = (difficulty) => {
    const level = (typeof difficulty === 'string' ? difficulty : '').toLowerCase()
    if (level === 'medium') return 90
    if (level === 'hard') return 120
    return 60
  }

  const formatSecondsToClock = (totalSeconds) => {
    const safe = Math.max(0, Math.floor(totalSeconds || 0))
    const minutes = Math.floor(safe / 60)
    const seconds = safe % 60
    return `${String(minutes).padStart(2, '0')}:${String(seconds).padStart(2, '0')}`
  }

  const updateQuizTimerDisplay = () => {
    const timerValueEl = document.getElementById('quiz-timer-value')
    if (timerValueEl) {
      timerValueEl.textContent = formatSecondsToClock(questionTimeRemaining)
    }
  }

  const clearQuizTimer = () => {
    if (questionTimerId) {
      clearInterval(questionTimerId)
      questionTimerId = null
    }
    onTimerExpired = null
  }

  const startQuizTimer = (durationSeconds, timeoutCallback) => {
    clearQuizTimer()

    questionTimeRemaining = typeof durationSeconds === 'number'
      ? durationSeconds
      : getQuestionDurationSeconds(quizState?.difficulty)

    updateQuizTimerDisplay()

    onTimerExpired = typeof timeoutCallback === 'function' ? timeoutCallback : null

    if (questionTimeRemaining <= 0) {
      const callback = onTimerExpired
      clearQuizTimer()
      if (typeof callback === 'function') {
        callback()
      }
      return
    }

    questionTimerId = setInterval(() => {
      questionTimeRemaining -= 1
      if (questionTimeRemaining <= 0) {
        questionTimeRemaining = 0
        updateQuizTimerDisplay()
        const callback = onTimerExpired
        clearQuizTimer()
        if (typeof callback === 'function') {
          callback()
        }
      } else {
        updateQuizTimerDisplay()
      }
    }, 1000)
  }

  const escapeHtml = (value) => {
    if (value === null || value === undefined) {
      return ''
    }
    return String(value)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;')
  }

  const buildQuestionCard = (question, index) => {
    const article = document.createElement('article')
    article.className = 'quiz-card'

    const questionNumber = index + 1
    const optionsMarkup = (Array.isArray(question.options) ? question.options : []).map((option, optionIndex) => {
      const optionId = `question-${index}-option-${optionIndex}`
      return `
        <label class="quiz-option" for="${optionId}">
          <input type="radio" id="${optionId}" name="question-${index}" value="${escapeHtml(option)}" data-question-index="${index}">
          <span>${escapeHtml(option)}</span>
        </label>
      `
    }).join('')

    article.innerHTML = `
      <h2 class="quiz-question">Q${questionNumber}. ${escapeHtml(question.question)}</h2>
      <div class="quiz-options">
        ${optionsMarkup}
      </div>
    `

    return article
  }

  const attachExclusiveSelection = (root) => {
    if (root.dataset.quizSelectionBound === 'true') return
    root.dataset.quizSelectionBound = 'true'
    root.addEventListener('change', (event) => {
      const option = event.target
      if (!option.matches('.quiz-option input[type="radio"]') || !option.checked) return
      const index = Number(option.dataset.questionIndex)
      if (Number.isInteger(index)) answersSelected[index] = option.value
      root.querySelectorAll('.quiz-option').forEach((row) => {
        row.classList.toggle('is-selected', Boolean(row.querySelector('input:checked')))
      })
    })
  }

  const renderQuiz = () => {
    const rawData = localStorage.getItem('quizData')

    if (!rawData) {
      window.location.href = '/landing'
      return
    }

    try {
      quizState = JSON.parse(rawData)
    } catch (error) {
      console.error('Failed to parse saved quiz data:', error)
      window.location.href = '/landing'
      return
    }

    const {
      role = 'General',
      difficulty = '',
      questions = []
    } = quizState || {}

    if (timerContainerEl) {
      timerContainerEl.style.display = ''
    }

    const label = document.getElementById('quiz-label')
    const meta = document.getElementById('quiz-meta')
    const questionsContainer = document.getElementById('quiz-questions')
    const prevBtn = document.getElementById('prev-question-btn')
    const nextBtn = document.getElementById('next-question-btn')
    const submitButton = submitButtonEl

    if (!label || !meta || !questionsContainer || !submitButton || !prevBtn || !nextBtn) {
      console.warn('Quiz layout is missing required elements.')
      return
    }

    label.textContent = `${role} Assessment`

    const metaParts = []
    if (difficulty) {
      metaParts.push(`Difficulty: ${difficulty}`)
    }
    if (typeof quizState?.requested === 'number' && typeof quizState?.available === 'number' && quizState.available < quizState.requested) {
      metaParts.push(`Showing ${questions.length} of ${quizState.requested} requested`)
    }
    metaParts.push(`Questions: ${questions.length}`)
    meta.textContent = metaParts.join(' • ')

    if (!questions.length) {
      questionsContainer.innerHTML = '<p class="quiz-empty">No quiz questions were found. Please return and try a different selection.</p>'
      submitButton.disabled = true
      prevBtn.style.display = 'none'
      nextBtn.style.display = 'none'
      questionTimeRemaining = 0
      updateQuizTimerDisplay()
      clearQuizTimer()
      return
    }

    const handleTimeout = () => {
      if (isLocked) return
      if (currentQuestionIndex < questions.length - 1) {
        currentQuestionIndex += 1
        renderCurrent()
      } else {
        completeQuizSubmission({ reason: 'timeout' })
      }
    }

    const startCurrentQuestionTimer = () => {
      if (isLocked) {
        clearQuizTimer()
        return
      }
      startQuizTimer(getQuestionDurationSeconds(difficulty), handleTimeout)
    }

    const renderCurrent = () => {
      clearQuizTimer()

      const question = questions[currentQuestionIndex]
      const optionsMarkup = (Array.isArray(question.options) ? question.options : []).map((option, optionIndex) => {
        const optionId = `question-${currentQuestionIndex}-option-${optionIndex}`
        const checked = answersSelected[currentQuestionIndex] === option ? 'checked' : ''
        return `
          <label class="quiz-option" for="${optionId}">
            <input type="radio" id="${optionId}" name="question-${currentQuestionIndex}" value="${escapeHtml(option)}" data-question-index="${currentQuestionIndex}" ${checked}>
            <span>${escapeHtml(option)}</span>
          </label>
        `
      }).join('')

      const markup = `
        <h2 class="quiz-question">Q${currentQuestionIndex + 1}. ${escapeHtml(question.question)}</h2>
        <div class="quiz-options">${optionsMarkup}</div>
      `

      questionsContainer.innerHTML = markup
      attachExclusiveSelection(questionsContainer)
      questionsContainer.querySelectorAll('.quiz-option').forEach((row) => {
        row.classList.toggle('is-selected', Boolean(row.querySelector('input:checked')))
      })

      if (isLocked) {
        questionsContainer.querySelectorAll('input[type="radio"]').forEach((el) => {
          el.disabled = true
        })
      }

      prevBtn.style.visibility = currentQuestionIndex === 0 ? 'hidden' : 'visible'
      nextBtn.style.visibility = currentQuestionIndex === questions.length - 1 ? 'hidden' : 'visible'
      submitButton.style.display = currentQuestionIndex === questions.length - 1 ? 'inline-flex' : 'none'
      if (typeof submitButton.__gooRefresh === 'function') submitButton.__gooRefresh()
      if (typeof prevBtn.__gooRefresh === 'function') prevBtn.__gooRefresh()
      if (typeof nextBtn.__gooRefresh === 'function') nextBtn.__gooRefresh()

      startCurrentQuestionTimer()
    }

    const goPrev = () => {
      if (isLocked) return
      if (currentQuestionIndex > 0) {
        currentQuestionIndex -= 1
        renderCurrent()
      }
    }

    const goNext = () => {
      if (isLocked) return
      if (currentQuestionIndex < questions.length - 1) {
        currentQuestionIndex += 1
        renderCurrent()
      }
    }

    prevBtn.addEventListener('click', goPrev)
    nextBtn.addEventListener('click', goNext)

    renderCurrent()
    quizStartedAt = Date.now()
  }

  const calculateScore = () => {
    if (!quizState || !Array.isArray(quizState.questions)) {
      return { score: 0, total: 0 }
    }

    let score = 0

    quizState.questions.forEach((question, index) => {
      if (answersSelected[index] && answersSelected[index] === question.correct_answer) {
        score += 1
      }
    })

    return { score, total: quizState.questions.length }
  }

  const showConfirm = (onContinue) => {
    const overlay = document.createElement('div')
    overlay.className = 'center-confirm-overlay'
    overlay.innerHTML = `
      <div class="center-confirm-modal" role="dialog" aria-modal="true" aria-labelledby="confirm-title">
        <h3 id="confirm-title" class="center-confirm-title">Submit Quiz</h3>
        <p class="center-confirm-text">Submit this quiz? You cannot change your answers afterward.</p>
        <div class="center-confirm-actions">
          <button type="button" class="delete-cancel-btn" id="confirm-cancel">Cancel</button>
          <button type="button" class="delete-confirm-btn" id="confirm-continue">Continue</button>
        </div>
      </div>
    `
    document.body.appendChild(overlay)
    const cancelBtn = overlay.querySelector('#confirm-cancel')
    const contBtn = overlay.querySelector('#confirm-continue')
    cancelBtn.focus()
    cancelBtn.addEventListener('click', () => {
      overlay.remove()
      submitButtonEl?.focus()
    })
    overlay.addEventListener('keydown', event => {
      if (event.key === 'Escape') cancelBtn.click()
    })
    contBtn.addEventListener('click', () => {
      overlay.remove()
      if (typeof onContinue === 'function') onContinue()
    })
  }

  const lockQuiz = () => {
    if (isLocked) return
    isLocked = true
    clearQuizTimer()
    questionTimeRemaining = 0
    updateQuizTimerDisplay()
    if (timerContainerEl) {
      timerContainerEl.style.display = 'none'
    }
    const shell = document.querySelector('.quiz-shell')
    if (shell) shell.classList.add('quiz-locked')
    document.querySelectorAll('#quiz-questions input[type="radio"]').forEach((el) => {
      el.disabled = true
    })
  }

  const completeQuizSubmission = ({ reason = 'manual' } = {}) => {
    if (isLocked) return

    if (submitButtonEl && typeof submitButtonEl.__gooStopIntro === 'function') {
      submitButtonEl.__gooStopIntro()
    }

    lockQuiz()

    const { score, total } = calculateScore()

    if (resultContainerEl) {
      resultContainerEl.classList.add('is-visible')
    }

    renderRichResult({ score, total })

    if (reason === 'timeout' && resultContainerEl && !resultContainerEl.querySelector('.quiz-timeout-note')) {
      const note = document.createElement('p')
      note.className = 'quiz-timeout-note'
      note.textContent = '⏰ Quiz submitted automatically because time expired.'
      resultContainerEl.insertAdjacentElement('afterbegin', note)
    }

    try {
      if (window.IS_AUTHENTICATED) {
        const elapsedSeconds = quizStartedAt ? Math.max(0, Math.round((Date.now() - quizStartedAt) / 1000)) : null
        fetch('/api/save_quiz_result', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            role: quizState?.role || 'Quiz',
            difficulty: quizState?.difficulty || '',
            score,
            total,
            selections: answersSelected,
            questions: (quizState?.questions || []).map(q => ({
              question: q.question,
              correct_answer: q.correct_answer,
              options: q.options
            })),
            duration_seconds: elapsedSeconds
          })
        }).then(r => r.json()).then(resp => {
          if (!resp.success) {
            console.warn('Quiz result save failed:', resp.error)
          }
        }).catch(err => console.warn('Quiz save error', err))
      }
    } catch (e) {
      console.warn('Quiz save threw', e)
    }

    const qWrap = document.getElementById('quiz-questions')
    if (qWrap) qWrap.style.display = 'none'
    const nav = document.querySelector('.quiz-nav')
    if (nav) nav.style.display = 'none'

    if (submitButtonEl) {
      submitButtonEl.disabled = true
      submitButtonEl.style.display = 'none'
    }

    if (retakeButtonEl) {
      retakeButtonEl.style.display = 'inline-flex'
    }
  }

  const renderRichResult = ({ score, total }) => {
    const wrong = Math.max(0, total - score)
    const percent = total > 0 ? Math.round((score / total) * 100) : 0
    const resultContainer = document.getElementById('quiz-result')
    if (!resultContainer) return
    resultContainer.classList.add('quiz-result-rich')
    resultContainer.innerHTML = `
      <div class="result-wrap">
        <div class="result-pie" id="result-pie">
          <svg viewBox="0 0 100 100" role="img" aria-label="Quiz score: ${percent}%. Green shows correct answers.">
            <g fill="none" stroke-width="16" stroke-linecap="round" transform="rotate(-90 50 50)">
              <circle cx="50" cy="50" r="42" pathLength="100" stroke="#086bdc" />
              <circle cx="50" cy="50" r="42" pathLength="100" stroke="#2ca34f" visibility="hidden" />
            </g>
            <text x="50" y="50" text-anchor="middle" dominant-baseline="central" fill="currentColor" font-size="16" font-weight="700">0%</text>
          </svg>
        </div>
        <div class="result-stats">
          <div class="stat-card">
            <span class="stat-label stat-total">Total Questions</span>
            <span class="stat-value">${total}</span>
          </div>
          <div class="stat-card">
            <span class="stat-label stat-ok">Correct Answers</span>
            <span class="stat-value">${score}</span>
          </div>
          <div class="stat-card">
            <span class="stat-label stat-bad">Wrong Answers</span>
            <span class="stat-value">${wrong}</span>
          </div>
        </div>
      </div>
    `
    const [remainingArc, correctArc] = resultContainer.querySelectorAll('.result-pie circle')
    const scoreLabel = resultContainer.querySelector('.result-pie text')
    const circumference = 2 * Math.PI * 42
    const drawArc = (arc, offset, share) => {
      arc.setAttribute('visibility', share > 0 ? 'visible' : 'hidden')
      if (share === 0 || share === 100) {
        arc.removeAttribute('stroke-dasharray')
        arc.removeAttribute('stroke-width')
        return
      }
      // Reserve space for the round caps and the gap at each join.
      const gap = Math.min(0.65, share / 4)
      const width = Math.min(16, (share - gap) * circumference / 100)
      const inset = (gap + width * 100 / circumference) / 2
      arc.setAttribute('stroke-width', width)
      arc.setAttribute('stroke-dasharray', `${Math.max(0, share - 2 * inset)} 100`)
      arc.setAttribute('stroke-dashoffset', -(offset + inset))
    }
    let start = null
    const duration = 900
    const animate = (ts) => {
      if (!start) start = ts
      const t = Math.min(1, (ts - start) / duration)
      const val = percent * t
      drawArc(remainingArc, 0, 100 - val)
      drawArc(correctArc, 100 - val, val)
      scoreLabel.textContent = `${Math.round(val)}%`
      if (t < 1) requestAnimationFrame(animate)
    }
    requestAnimationFrame(animate)
    // attach download button (ensure single instance)
    try {
      // remove existing if present
      const existing = resultContainer.querySelector('#downloadResultBtn')
      if (existing) existing.remove()
      const btn = document.createElement('button')
      btn.id = 'downloadResultBtn'
      btn.className = 'result-download-btn'
      btn.dataset.tooltip = 'Download Result'
      btn.setAttribute('aria-label', 'Download Result')
      btn.innerHTML = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3v11m0 0 4-4m-4 4-4-4"/><path d="M4 17v2a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-2"/></svg>`
      const isMobile = window.matchMedia('(max-width: 640px)').matches
      const pieTarget = document.getElementById('result-pie')
      const targetForDownload = (isMobile && pieTarget) ? pieTarget : resultContainer
      targetForDownload.appendChild(btn)

      // Summary button: shows full question/answer breakdown
      const existingSummary = resultContainer.querySelector('#showSummaryBtn')
      if (existingSummary) existingSummary.remove()
      const summaryBtn = document.createElement('button')
      summaryBtn.id = 'showSummaryBtn'
      summaryBtn.className = 'result-summary-btn'
      summaryBtn.type = 'button'
      // The outline SVG follows the active theme through currentColor.
      summaryBtn.innerHTML = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="4" y="3" width="16" height="18" rx="2"/><path d="M8 8h8M8 12h8M8 16h5"/></svg>`
      summaryBtn.dataset.tooltip = 'Show Result'
      summaryBtn.setAttribute('aria-label', 'Show full summary of questions')
      const targetForSummary = (isMobile && pieTarget) ? pieTarget : resultContainer
      targetForSummary.appendChild(summaryBtn)

      summaryBtn.addEventListener('click', () => {
        try {
          const modal = document.createElement('dialog')
          modal.className = 'summary-modal'
          modal.setAttribute('aria-labelledby', 'quiz-summary-title')
          modal.innerHTML = `
            <header class="summary-header">
              <h2 id="quiz-summary-title">Quiz Summary</h2>
              <button type="button" class="summary-close" aria-label="Close summary" autofocus>&times;</button>
            </header>
            <section class="summary-body" aria-label="Answer review" aria-live="polite"></section>
            <nav class="summary-index" aria-label="Choose a question"></nav>
          `
          const body = modal.querySelector('.summary-body')
          const navigation = modal.querySelector('.summary-index')
          let activeButton
          quizState.questions.forEach((question, index) => {
            const choice = answersSelected[index]
            const correct = question.correct_answer
            const review = document.createElement('article')
            review.className = 'summary-question'
            const heading = document.createElement('header')
            const title = document.createElement('h3')
            title.textContent = question.question
            const status = document.createElement('small')
            status.dataset.outcome = !choice ? 'skipped' : choice === correct ? 'correct' : 'incorrect'
            const outcome = !choice ? 'Not attempted' : choice === correct ? 'Correct' : 'Incorrect'
            status.textContent = `Question ${index + 1} · ${outcome}`
            heading.append(status, title)
            const options = document.createElement('ul')
            options.className = 'summary-options'
            for (const option of question.options || []) {
              const row = document.createElement('li')
              const label = document.createElement('span')
              label.textContent = option
              row.append(label)
              if (option === correct || option === choice) {
                const note = document.createElement('small')
                note.textContent = option === correct
                  ? (option === choice ? 'Your answer · Correct' : 'Correct answer')
                  : 'Your answer'
                row.dataset.outcome = option === correct ? 'correct' : 'incorrect'
                row.append(note)
              }
              options.append(row)
            }
            review.append(heading, options)
            const button = document.createElement('button')
            button.type = 'button'
            button.textContent = index + 1
            button.setAttribute('aria-label', `Question ${index + 1}, ${outcome}`)
            const selectQuestion = () => {
              if (activeButton) activeButton.removeAttribute('aria-current')
              button.setAttribute('aria-current', 'true')
              activeButton = button
              body.replaceChildren(review)
              body.scrollTop = 0
            }
            button.addEventListener('click', selectQuestion)
            navigation.append(button)
            if (index === 0) selectQuestion()
          })
          modal.querySelector('.summary-close').addEventListener('click', () => modal.close())
          modal.addEventListener('click', event => {
            if (event.target !== modal) return
            const box = modal.getBoundingClientRect()
            if (event.clientX < box.left || event.clientX > box.right ||
                event.clientY < box.top || event.clientY > box.bottom) modal.close()
          })
          modal.addEventListener('close', () => {
            modal.remove()
            summaryBtn.focus()
          }, { once: true })
          document.body.append(modal)
          modal.showModal()
        } catch (err) {
          console.warn('Failed to render summary', err)
        }
      })

      btn.addEventListener('click', () => {
        // Build the summary data once
        const totalQuestions = total || (quizState?.questions?.length || 0)
        const attempted = answersSelected.filter(Boolean).length || 0
        const correct = score || 0
        const incorrect = Math.max(0, attempted - correct)
        const role = quizState?.role || ''
        const difficulty = quizState?.difficulty || ''
        const percent = totalQuestions ? Math.round((correct / totalQuestions) * 100) : 0
        const questions = quizState?.questions || []

  const generatePdf = async () => {
          // helper to load script dynamically
          const loadScript = (src) => new Promise((resolve, reject) => {
            if (document.querySelector(`script[src="${src}"]`)) return resolve()
            const s = document.createElement('script')
            s.src = src
            s.onload = () => resolve()
            s.onerror = (e) => reject(e)
            document.head.appendChild(s)
          })

          try {
            // ensure jsPDF constructor is available
            let jsPDFCtor = (window.jspdf && window.jspdf.jsPDF) || window.jsPDF || (window.jspdf && window.jspdf.default && window.jspdf.default.jsPDF)
            if (typeof jsPDFCtor !== 'function') {
              // try to load from CDN
              const jsPdfSrc = 'https://cdn.jsdelivr.net/npm/jspdf@2.5.1/dist/jspdf.umd.min.js'
              await loadScript(jsPdfSrc).catch(() => {})
              jsPDFCtor = (window.jspdf && window.jspdf.jsPDF) || window.jsPDF || (window.jspdf && window.jspdf.default && window.jspdf.default.jsPDF)
            }
            if (typeof jsPDFCtor !== 'function') throw new Error('jsPDF not found')

            // try to capture the pie chart as image using html2canvas if available
            let pieImageData = null
            try {
              if (typeof window.html2canvas !== 'function') {
                // attempt to load html2canvas
                await loadScript('https://cdnjs.cloudflare.com/ajax/libs/html2canvas/1.4.1/html2canvas.min.js').catch(() => {})
              }
              if (typeof window.html2canvas === 'function') {
                const pieEl = document.querySelector('.result-pie')
                if (pieEl) {
                  const canvas = await window.html2canvas(pieEl, { backgroundColor: null, scale: 2 })
                  pieImageData = canvas.toDataURL('image/png')
                }
              }
            } catch (e) {
              console.warn('html2canvas failed, pie image will be omitted', e)
            }

            const doc = new jsPDFCtor({ unit: 'pt', format: 'a4' })
            const pageWidth = doc.internal.pageSize.getWidth()
            const pageHeight = doc.internal.pageSize.getHeight()
            const margin = 48

            // Helper: draw key/value pair with value right-aligned
            const drawKV = (label, value, yPos, valueColor) => {
              doc.setFont('helvetica', 'normal')
              doc.setFontSize(12)
              doc.setTextColor(80, 88, 100)
              doc.text(label, margin, yPos)
              doc.setFont('helvetica', 'bold')
              if (valueColor) doc.setTextColor(...valueColor)
              const valueStr = String(value)
              const valueWidth = doc.getTextWidth(valueStr)
              doc.text(valueStr, pageWidth - margin - valueWidth, yPos)
              // reset color
              doc.setTextColor(80, 88, 100)
            }

            // Cover page
            doc.setFillColor(18, 31, 56)
            doc.rect(0, 0, pageWidth, 140, 'F')
            doc.setTextColor(255, 255, 255)
            doc.setFont('helvetica', 'bold')
            doc.setFontSize(34)
            doc.text('InterviewBot', margin, 80)
            doc.setFontSize(11)
            doc.setFont('helvetica', 'normal')
            const participant = quizState?.userName || quizState?.user || 'Participant'
            const now = new Date().toLocaleString()
            doc.text(`Participant: ${participant}`, margin, 104)
            doc.text(`Generated: ${now}`, margin, 120)
            // pie on cover (center-right)
            if (pieImageData) {
              const imgW = 120
              const imgH = 120
              doc.addImage(pieImageData, 'PNG', pageWidth - margin - imgW, 12, imgW, imgH)
            }

            // Summary: render on the same page below the cover header
            doc.setFont('helvetica', 'bold')
            doc.setFontSize(18)
            doc.setTextColor(18, 24, 39)
            const summaryStartY = 160
            doc.text('Quiz Summary', margin, summaryStartY)
            // divider
            doc.setDrawColor(220)
            doc.setLineWidth(0.5)
            doc.line(margin, summaryStartY + 6, pageWidth - margin, summaryStartY + 6)

            let y = summaryStartY + 28
            const rowGap = 28

            drawKV('Total Questions', totalQuestions, y)
            y += rowGap
            drawKV('Attempted', attempted, y)
            y += rowGap
            drawKV('Right', correct, y)
            y += rowGap
            drawKV('Incorrect', incorrect, y)
            y += rowGap
            drawKV('Total Result (%)', `${percent}%`, y, [6, 95, 70])
            y += rowGap
            drawKV('Role', role || 'N/A', y)
            y += rowGap
            drawKV('Difficulty', difficulty || 'N/A', y)

            // Footer: single page number
            doc.setFontSize(10)
            doc.setTextColor(140)
            doc.text(`1 / 1`, pageWidth - margin, pageHeight - 30, { align: 'right' })

            const ts = new Date().toISOString().replace(/[:.]/g, '-')
            doc.save(`quiz_result_${ts}.pdf`)
          } catch (err) {
            console.warn('Failed to generate PDF:', err)
            // fallback to text download
            const fallback = []
            fallback.push('Quiz Result Summary')
            fallback.push('-------------------')
            fallback.push(`Total Questions: ${totalQuestions}`)
            fallback.push(`Attempted Questions: ${attempted}`)
            fallback.push(`Right Questions: ${correct}`)
            fallback.push(`Incorrect Questions: ${incorrect}`)
            fallback.push(`Total Result: ${percent}%`)
            fallback.push(`Role: ${role}`)
            fallback.push(`Difficulty: ${difficulty}`)
            const blob = new Blob([fallback.join('\n')], { type: 'text/plain' })
            const url = URL.createObjectURL(blob)
            const a = document.createElement('a')
            a.href = url
            const ts = new Date().toISOString().replace(/[:.]/g, '-')
            a.download = `quiz_result_${ts}.txt`
            document.body.appendChild(a)
            a.click()
            setTimeout(() => { document.body.removeChild(a); URL.revokeObjectURL(url) }, 150)
          }
        }

        // If jsPDF is present, generate immediately; otherwise try loading it dynamically then generate
        const hasJsPdf = !!((window.jspdf && window.jspdf.jsPDF) || window.jsPDF)
        if (hasJsPdf) {
          generatePdf()
          return
        }

        // Dynamically load jsPDF if not present
        const scriptSrc = 'https://cdn.jsdelivr.net/npm/jspdf@2.5.1/dist/jspdf.umd.min.js'
        const existingScript = document.querySelector(`script[src="${scriptSrc}"]`)
        if (existingScript) {
          existingScript.addEventListener('load', generatePdf)
          existingScript.addEventListener('error', generatePdf)
          return
        }
        const s = document.createElement('script')
        s.src = scriptSrc
        s.onload = generatePdf
        s.onerror = generatePdf
        document.head.appendChild(s)
      })
    } catch (e) {
      console.warn('Failed to attach download button', e)
    }
  }

  document.addEventListener('DOMContentLoaded', () => {
    submitButtonEl = document.getElementById('submit-quiz-btn')
    retakeButtonEl = document.getElementById('retake-quiz-btn')
    resultContainerEl = document.getElementById('quiz-result')
    timerContainerEl = document.getElementById('quiz-timer')

    if (!submitButtonEl || !retakeButtonEl || !resultContainerEl) {
      return
    }

    submitButtonEl.addEventListener('click', () => {
      if (isLocked) return
      if (!quizState || !Array.isArray(quizState.questions) || !quizState.questions.length) return
      showConfirm(() => completeQuizSubmission({ reason: 'manual' }))
    })

    retakeButtonEl.addEventListener('click', () => {
      clearQuizTimer()
      localStorage.removeItem('quizData')
      window.location.href = '/landing'
    })

    updateQuizTimerDisplay()
    renderQuiz()
  })

  window.addEventListener('beforeunload', clearQuizTimer)
})()
