// Shows one question at a time. Scoring is NOT done here - the server does it.
const questions = document.querySelectorAll(".question");
const prev = document.getElementById("prev");
const next = document.getElementById("next");
const submit = document.getElementById("submit");
let current = 0;

function show(i) {
  current = i;
  questions.forEach((q, n) => q.classList.toggle("active", n === i));
  prev.style.visibility = i === 0 ? "hidden" : "visible";
  next.style.display = i === questions.length - 1 ? "none" : "inline-block";
  submit.style.display = i === questions.length - 1 ? "inline-block" : "none";
  document.getElementById("counter").textContent = "Question " + (i + 1) + " of " + questions.length;
  document.getElementById("bar").style.width = ((i + 1) / questions.length * 100) + "%";
}

prev.onclick = () => show(current - 1);
next.onclick = () => show(current + 1);

document.querySelectorAll(".option input").forEach(radio => {
  radio.addEventListener("change", () => {
    radio.closest(".question").querySelectorAll(".option").forEach(o => o.classList.remove("selected"));
    radio.closest(".option").classList.add("selected");
  });
});

document.getElementById("quizForm").addEventListener("submit", e => {
  const unanswered = [...questions].filter(q => !q.querySelector("input:checked")).length;
  const msg = unanswered ? unanswered + " question(s) unanswered. Submit anyway?" : "Submit your quiz?";
  if (!confirm(msg)) e.preventDefault();
});

show(0);
