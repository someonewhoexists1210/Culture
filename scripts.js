const login = async (e) => {
  const form = e.target;
  localStorage.clear();
  localStorage.setItem('username', form.username.value);
  localStorage.setItem('password', form.password.value);
  const username = localStorage.getItem('username');
  const password = localStorage.getItem('password');
  if (!username) {
    alert('Please register first.');
    return;
  }
  const response = await fetch('http://127.0.0.1:8000/api/login/', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      username: username,
      password: password,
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
  return response;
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
  var res = await response.json();
  if (response.ok) {
    localStorage.setItem('authToken', res.access);
    return res;
  } else {
    if (response.status == 401) {
      alert("Token expired. Please login again.");
      localStorage.clear();
    }
    return res;

  }
}

const getDiscussionDetail = async (id) => {
  const token = localStorage.getItem('authToken'); // Retrieve the token
  const response = await fetch('http://127.0.0.1:8000/api/discussions/' + id, {
    method: 'GET',
    headers: {"Authorization": `Bearer ${token}`},
  });
  return await response.json();
}

const getDiscussions = async () => {
  const token = localStorage.getItem('authToken'); // Retrieve the token
  const response = await fetch('http://127.0.0.1:8000/api/discussions/', {
    method: 'GET',
    headers: {"Authorization": `Bearer ${token}`},
  });
  return await response.json()
}

const getConvo = async (id) => {
  const token = localStorage.getItem('authToken'); // Retrieve the token
  const response = await fetch('http://127.0.1:8000/api/conversation/' + id, {
    method: 'GET',
    headers: {"Authorization": `Bearer ${token}`},
  });
  if (response.ok) {
    return await response.json();
  }
  else {
    const error = await response.json();
    alert("Error: " + error.detail);
    return null;
  }
}

const chat = async (e) => {
  const token = localStorage.getItem('authToken'); // Retrieve the token
  const form = e.target;
  const object = {
    "text": form.text.value,
    "discussion": Number(form.discussion.value),
    "parent": Number(form.parent.value),
  };
  try {
    const response = await fetch("http://127.0.1:8000/api/chat/", {
      method: "POST",
      headers: {
        "Authorization": "Bearer " + token,
        "Content-Type": "application/json",
      },
      body: JSON.stringify(object)
    });
    return await response.json();
  }
  catch (err) {
    alert("Error: " + err.message);
  };
}

const comment = async (e) => {
  const token = localStorage.getItem('authToken'); // Retrieve the token
  const form = e.target;

  var object = {
    "text": form.text.value,
    "discussion": Number(form.discussion.value),
    "parent": Number(form.parent.value),
  };
  try {
    const response = await fetch("http://127.0.1:8000/api/comments/", {
      method: "POST",
      headers: {
        "Authorization": "Bearer " + token,
        "Content-Type": "application/json",
      },
      body: JSON.stringify(object)
    });
    return await response.json();
  }
  catch (err) {
    alert("Error: " + err.message);
  };
}

const upload = async (e) => {
    const form = e.target;
    const formData = new FormData();

    // Append fields
    formData.append("title", form.title.value);
    formData.append("description", form.description.value);
    formData.append("category", Number(form.category.value));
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

        return await response.json();
    } catch (err) {
        alert("Error: " + err.message);
    };
}

const register = async (e) => {
  const form = e.target;
  const formData = new FormData();

  // Append fields
  formData.append("username", form.username.value);
  formData.append("age", form.age);

  localStorage.clear();
  try {
    const response = await fetch("http://127.0.0.1:8000/api/register/", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        username: form.username.value,
        age: form.age.value,
      }),
    });
    if (response.ok) {
      const data = await response.json();
      localStorage.setItem('authToken', data.access);
      localStorage.setItem('refreshToken', data.refresh);
      localStorage.setItem('username', form.username.value);
      return data;
    } else {
      const error = await response.json();
      return error
    }
  } catch (err) {
    alert("Error: " + err.message);
  };
}

const getDetailObj = async (id) => {
  const token = localStorage.getItem('authToken'); // Retrieve the token
  const response = await fetch('http://127.0.1:8000/api/library/' + id, {
    method: 'GET',
    headers: {"Authorization": `Bearer ${token}`},
  });
  if (response.ok) {
    return await response.json();
  }
}
const getCategories = async () => {
  const token = localStorage.getItem('authToken'); // Retrieve the token
  const response = await fetch('http://127.0.1:8000/api/categories/', {
    method: 'GET',
    headers: { "Authorization": `Bearer ${token}` },
  });
  return await response.json();
}

const makeDiscussion = async (e) => {
  const form = e.target;
  const formData = new FormData();

  // Append fields
  formData.append("title", form.title.value);
  formData.append("text", form.text.value);
  try {
    const token = localStorage.getItem("authToken");  

    const response = await fetch("http://127.0.1:8000/api/discussions/", {
      method: "POST",
      headers: {
        "Authorization": "Bearer " + token,
      },
      body: formData
    });
    return await response.json();
  }
  catch (err) {
    alert("Error: " + err.message);
  }
};

const logout = async () => { 
  localStorage.clear();
  return true;
}