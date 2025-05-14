const login = async () => {
  const response = await fetch('http://127.0.0.1:8000/api/login/', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      username: 'Admin',
    }),
  });
  const data = await response.json();
  if (!response.ok) {
    return data;
  }
  const token = data.access; // Assuming the response contains the token field
  localStorage.setItem('authToken', token);
  localStorage.setItem('refreshToken', data.refresh);
  return data;
};

const getAuth = async () => {
  const token = localStorage.getItem('authToken'); // Retrieve the token
  const response = await fetch('http://127.0.0.1:8000/api/auth/', {
    method: 'GET',
    headers: {
      'Authorization': `Bearer ${token}`, // Include the token in the Authorization header
    },
  });
  return response.ok;
};

const refreshToken = async () => {
  const token = localStorage.getItem('refreshToken'); // Retrieve the token
  const response = await fetch('http://127.0.1:8000/api/token/refresh/', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      refresh: token,
    }),
  });
  const data = await response.json();
  console.log(data);
}

const upload = async (e) => {
    const form = e.target;
    const formData = new FormData();

    // Append fields
    formData.append("title", form.title.value);
    formData.append("description", form.description.value);
    formData.append("category", form.category.value);
    formData.append("era", form.era.value);
    formData.append("region", form.region.value);
    formData.append("style", form.style.value);
    formData.append("author", form.author.value);
    formData.append("thumbnail", form.thumbnail.files[0]);

    // Append multiple files
    for (const file of form.files.files) {
        formData.append("files", file);  // DRF supports multiple if you used `getlist('files')`
    }

    try {
        const token = localStorage.getItem("authToken");  // You must have saved it after login

        const response = await fetch("http://127.0.0.1:8000/api/upload/", {
        method: "POST",
        headers: {
            "Authorization": "Bearer " + token,
        },
        body: formData
        });

        if (response.ok) {
        const data = await response.json();
        alert("Upload successful! ID: " + data.uniqueID);
        } else {
        const error = await response.json();
        alert("Upload failed: " + JSON.stringify(error));
        }
    } catch (err) {
        alert("Error: " + err.message);
    };
}

async function fetchData(e) {
  if (!localStorage.getItem('authToken')) {await login();}
  const isAuth = await getAuth();
  if (!isAuth) {
    await refreshToken();
    if (!await getAuth()) {
      await login();
      if (!await getAuth()) {
        alert('Login failed. Please try again.');
        return;
      }
    }
  }
  upload(e);
}


document.addEventListener('DOMContentLoaded', () => {
  var form = document.getElementById('uploadForm');
  if (form) {
    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      await fetchData(e);
    });
  }

});