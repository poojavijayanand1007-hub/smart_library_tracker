
const bookList = document.getElementById("bookList");
const searchInput = document.getElementById("searchInput");
const addBookForm = document.getElementById("addBookForm");
const formMessage = document.getElementById("formMessage");

async function loadBooks() {
  const search = encodeURIComponent(searchInput.value.trim());

  try {
    const response = await fetch(`/api/books?search=${search}`);

    if (!response.ok) throw new Error("Failed to load books");

    const books = await response.json();

    renderBooks(books);
    updateStats(books);
  } catch (error) {
    bookList.innerHTML =
      '<p class="empty">Could not connect to the backend.</p>';
  }
}

function updateStats(books) {
  document.getElementById("totalTitles").textContent = books.length;

  document.getElementById("totalCopies").textContent =
    books.reduce((sum, b) => sum + Number(b.total_copies || 0), 0);

  document.getElementById("availableCopies").textContent =
    books.reduce((sum, b) => sum + Number(b.available || 0), 0);

  document.getElementById("borrowedCopies").textContent =
    books.reduce((sum, b) => sum + Number(b.borrowed || 0), 0);
}

function renderBooks(books) {
  if (!books.length) {
    bookList.innerHTML = '<p class="empty">No matching books found.</p>';
    return;
  }

  bookList.innerHTML = books.map(book => {
    const available = Number(book.available || 0) > 0;

    return `
      <article class="book-card">
        <div class="book-top">
          <div>
            <h3>${escapeHTML(book.title)}</h3>
            <p class="meta">By ${escapeHTML(book.author)}</p>
            <p class="meta">
              ${escapeHTML(book.subject)} · ${escapeHTML(book.edition)}
            </p>
          </div>

          <span class="status ${available ? "available" : "unavailable"}">
            ${available ? "Available" : "Out of stock"}
          </span>
        </div>

        <div class="stock-row">
          <span class="stock-pill">Total: ${Number(book.total_copies || 0)}</span>
          <span class="stock-pill">Available: ${Number(book.available || 0)}</span>
          <span class="stock-pill">Borrowed: ${Number(book.borrowed || 0)}</span>
          <span class="stock-pill">Rack: ${escapeHTML(book.rack)}</span>
        </div>

        <div class="actions">
          <button ${available ? "" : "disabled"}
            onclick="changeBook(${book.id}, 'borrow')">
            Issue demo copy
          </button>

          <button class="secondary"
            ${Number(book.borrowed || 0) > 0 ? "" : "disabled"}
            onclick="changeBook(${book.id}, 'return')">
            Return demo copy
          </button>
        </div>
      </article>
    `;
  }).join("");
}

function escapeHTML(value) {
  return String(value ?? "").replace(/[&<>"']/g, char => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#39;"
  })[char]);
}

async function changeBook(id, action) {
  try {
    const response = await fetch(`/api/books/${id}/${action}`, {
      method: "POST"
    });

    const result = await response.json();

    if (!response.ok) {
      alert(result.error || "Something went wrong.");
    } else {
      await loadBooks();
    }
  } catch (error) {
    alert("Could not connect to server.");
  }
}

searchInput.addEventListener("input", loadBooks);

addBookForm.addEventListener("submit", async event => {
  event.preventDefault();

  const data = Object.fromEntries(new FormData(addBookForm).entries());
  data.total = Number(data.total);

  try {
    const response = await fetch("/api/books", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify(data)
    });

    const result = await response.json();

    formMessage.textContent = result.message || result.error;
    formMessage.style.color = response.ok ? "#137447" : "#b42318";

    if (response.ok) {
      addBookForm.reset();
      await loadBooks();
    }
  } catch (error) {
    formMessage.textContent = "Could not connect to server.";
  }
});

loadBooks();
