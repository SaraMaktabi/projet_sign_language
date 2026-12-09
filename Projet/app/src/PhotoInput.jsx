import React, { useEffect, useRef, useState } from "react";

function stopTracks(stream) {
  stream?.getTracks().forEach((track) => track.stop());
}

export default function PhotoInput({ photo, onPhoto }) {
  const [source, setSource] = useState("upload");
  const [preview, setPreview] = useState("");
  const [error, setError] = useState("");
  const [camera, setCamera] = useState("idle");
  const [dragging, setDragging] = useState(false);
  const stream = useRef(null);
  const cameraRequest = useRef(0);
  const video = useRef(null);
  const fileInput = useRef(null);

  useEffect(() => {
    const url = photo ? URL.createObjectURL(photo) : "";
    setPreview(url);
    return () => {
      if (url) URL.revokeObjectURL(url);
    };
  }, [photo]);

  useEffect(
    () => () => {
      cameraRequest.current += 1;
      stopTracks(stream.current);
    },
    [],
  );

  useEffect(() => {
    if (camera === "preview" && video.current) {
      video.current.srcObject = stream.current;
    }
  }, [camera]);

  function stopCamera() {
    cameraRequest.current += 1;
    stopTracks(stream.current);
    stream.current = null;
    setCamera("idle");
  }

  function changeSource(nextSource) {
    if (source === nextSource) return;
    stopCamera();
    onPhoto(null);
    setError("");
    setSource(nextSource);
  }

  function selectFile(file) {
    if (!file) return;
    if (!/\.(jpe?g|png)$/i.test(file.name) || file.size === 0) {
      onPhoto(null);
      setError("Choisis une photo JPEG ou PNG valide.");
      return;
    }
    setError("");
    onPhoto(file);
  }

  async function startCamera() {
    setError("");
    if (!navigator.mediaDevices?.getUserMedia) {
      setError("La caméra est accessible depuis localhost ou une adresse HTTPS.");
      return;
    }
    onPhoto(null);
    const requestId = ++cameraRequest.current;
    setCamera("starting");
    try {
      const feed = await navigator.mediaDevices.getUserMedia({
        audio: false,
        video: { width: { ideal: 1280 }, height: { ideal: 720 } },
      });
      if (requestId !== cameraRequest.current) {
        stopTracks(feed);
        return;
      }
      stream.current = feed;
      setCamera("preview");
    } catch (cause) {
      if (requestId !== cameraRequest.current) return;
      setCamera("idle");
      if (cause.name === "NotAllowedError") {
        setError("Autorise la caméra dans les paramètres de ce site, puis réessaie.");
      } else {
        setError("Caméra indisponible. Vérifie qu’elle est branchée et libre.");
      }
    }
  }

  function takePhoto() {
    const frame = video.current;
    if (!frame?.videoWidth || !frame.videoHeight) return;
    const canvas = document.createElement("canvas");
    canvas.width = frame.videoWidth;
    canvas.height = frame.videoHeight;
    canvas.getContext("2d").drawImage(frame, 0, 0);
    const requestId = cameraRequest.current;
    canvas.toBlob((blob) => {
      if (requestId !== cameraRequest.current) return;
      if (!blob) {
        setError("La photo n’a pas pu être prise. Réessaie.");
        return;
      }
      stopCamera();
      setError("");
      onPhoto(new File([blob], "camera.jpg", { type: "image/jpeg" }));
    }, "image/jpeg", 0.92);
  }

  const fromCamera = source === "camera";
  return (
    <section className="panel photo-panel" aria-labelledby="photo-title">
      <div className="panel-heading">
        <h2 id="photo-title">Photo de la main</h2>
        <p>Une seule main, les doigts bien visibles.</p>
      </div>
      <div className="segments source-switch" role="group" aria-label="Source de la photo">
        <button type="button" aria-pressed={!fromCamera} onClick={() => changeSource("upload")}>
          Importer
        </button>
        <button type="button" aria-pressed={fromCamera} onClick={() => changeSource("camera")}>
          Caméra du PC
        </button>
      </div>

      {fromCamera ? (
        <div className="photo-stage">
          {camera === "preview" ? (
            <video ref={video} aria-label="Aperçu de la caméra" autoPlay playsInline muted />
          ) : preview ? (
            <img src={preview} alt="Photo prise avec la caméra" />
          ) : (
            <div className="stage-prompt">
              <span className="lens-icon" aria-hidden="true" />
              <button
                className="button button-secondary"
                type="button"
                onClick={startCamera}
                disabled={camera === "starting"}
              >
                {camera === "starting" ? "Ouverture de la caméra…" : "Activer la caméra"}
              </button>
            </div>
          )}
        </div>
      ) : (
        <>
          <input
            ref={fileInput}
            type="file"
            accept=".jpg,.jpeg,.png,image/jpeg,image/png"
            aria-label="Choisir une photo de la main"
            hidden
            onChange={(event) => {
              selectFile(event.target.files[0]);
              event.target.value = "";
            }}
          />
          <div
            className={`photo-stage drop-zone${dragging ? " drop-active" : ""}`}
            onDragOver={(event) => {
              event.preventDefault();
              setDragging(true);
            }}
            onDragLeave={() => setDragging(false)}
            onDrop={(event) => {
              event.preventDefault();
              setDragging(false);
              selectFile(event.dataTransfer.files[0]);
            }}
          >
            {preview ? (
              <img
                src={preview}
                alt="Aperçu de la photo importée"
                onError={() => {
                  onPhoto(null);
                  setError("Image illisible. Choisis une autre photo.");
                }}
              />
            ) : (
              <div className="stage-prompt">
                <span className="upload-icon" aria-hidden="true">↑</span>
                <button className="button button-secondary" type="button" onClick={() => fileInput.current.click()}>
                  Choisir une photo
                </button>
                <p>ou dépose une image JPEG ou PNG ici</p>
              </div>
            )}
          </div>
        </>
      )}

      {error && <p className="notice error" role="alert">{error}</p>}
      {fromCamera && camera === "preview" && (
        <button className="button button-secondary photo-action" type="button" onClick={takePhoto}>
          Prendre une photo
        </button>
      )}
      {photo && (fromCamera ? (
        <button className="button button-secondary photo-action" type="button" onClick={startCamera}>
          Reprendre la photo
        </button>
      ) : (
        <button className="button button-secondary photo-action" type="button" onClick={() => fileInput.current.click()}>
          Changer de photo
        </button>
      ))}
    </section>
  );
}
