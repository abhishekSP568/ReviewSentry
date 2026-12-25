const box = document.querySelector("textarea");
if (box) box.addEventListener("input", () => {
  document.getElementById("count").textContent = box.value.length + " / 2000 characters ";
});
