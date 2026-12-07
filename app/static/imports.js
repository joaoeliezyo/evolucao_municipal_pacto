const fileInput = document.getElementById('import-file');
const chooseFile = document.getElementById('choose-file');
if (fileInput && chooseFile) {
  chooseFile.addEventListener('click', () => fileInput.click());
  fileInput.addEventListener('change', () => {
    document.getElementById('selected-file').textContent = fileInput.files[0]?.name || '';
  });
  fileInput.addEventListener('invalid', () => chooseFile.focus());
}
