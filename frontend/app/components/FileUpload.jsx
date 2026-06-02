"use client";

import { useState } from "react";

export default function FileUpload() {
  const [file, setFile] = useState(null);
  const [status, setStatus] = useState("");

  const handleUpload = async () => {
    if (!file) {
      setStatus("Please select a file.");
      return;
    }

    const formData = new FormData();
    formData.append("file", file);

    try {
      setStatus("Uploading...");

      const response = await fetch("http://localhost:8000/upload", {
        method: "POST",
        body: formData,
      });

      const data = await response.json();

      if (data.success) {
        setStatus("Upload successful!");
      } else {
        setStatus(data.message);
      }
    } catch (error) {
      console.error(error);
      setStatus("Upload failed.");
    }
  };

  return (
    <div className="p-4 border rounded-xl">
      <h2 className="text-xl font-semibold mb-4">Upload File</h2>

      <input
        type="file"
        accept=".pdf,.txt,.md"
        onChange={(e) => setFile(e.target.files?.[0] || null)}
      />

      <button
        onClick={handleUpload}
        className="mt-4 bg-blue-600 text-white px-4 py-2 rounded-lg"
      >
        Upload
      </button>

      {status && <p className="mt-4 text-sm">{status}</p>}
    </div>
  );
}
