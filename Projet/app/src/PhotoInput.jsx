import React, { useEffect, useRef, useState } from "react";
import { Handshape } from "./LetterGuide.jsx";
import "./camera.css";

function stopTracks(stream) {
  stream?.getTracks().forEach((track) => track.stop());
}

export default function PhotoInput({ photo, onPhoto, targetLetter, onLiveFrame }) {
  const [source, setSource] = useState(onLiveFrame ? "camera" : "upload");
  const [preview, setPreview] = useState("");
  const [error, setError] = useState("");
  const [camera, setCamera] = useState("idle");
  const [cameraReady, setCameraReady] = useState(false);
  const [showGuide, setShowGuide] = useState(true);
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

  useEffect(() => {
    if (!onLiveFrame || camera !== "preview" || !cameraReady) return;
    const controller = new AbortController();
    const frameCanvas = document.createElement("canvas");
    let timer;

    async function scan() {
      const frame = video.current;
      if (controller.signal.aborted || !frame?.videoWidth) return;
      const scale = Math.min(1, 960 / Math.max(frame.videoWidth, frame.videoHeight));
      frameCanvas.width = Math.round(frame.videoWidth * scale);
      frameCanvas.height = Math.round(frame.videoHeight * scale);
      frameCanvas.getContext("2d").drawImage(frame, 0, 0, frameCanvas.width, frameCanvas.height);
      const image = await new Promise((resolve) => frameCanvas.toBlob(resolve, "image/jpeg", .88));
      if (controller.signal.aborted) return;
      if (image) await onLiveFrame(image, controller.signal);
      if (!controller.signal.aborted) timer = window.setTimeout(scan, 550);
    }

    scan();
    return () => {
      controller.abort();
      window.clearTimeout(timer);
    };
  }, [camera, cameraReady, onLiveFrame]);

  function stopCamera() {
    cameraRequest.current += 1;
    stopTracks(stream.current);
    stream.current = null;
    setCameraReady(false);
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
      setError("Choose a valid JPEG or PNG photo.");
      return;
    }
    setError("");
    onPhoto(file);
  }

  async function startCamera() {
    setError("");
    if (!navigator.mediaDevices?.getUserMedia) {
      setError("The camera is available on localhost or over HTTPS.");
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
        setError("Allow camera access in your site settings, then try again.");
      } else {
        setError("Camera unavailable. Check that it’s connected and available.");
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
        setError("Couldn’t capture the photo. Try again.");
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
        <h2 id="photo-title">Hand photo</h2>
        <p>Show one hand with all fingers visible.</p>
      </div>
      {!onLiveFrame && <div className="segments source-switch" role="group" aria-label="Photo source">
        <button type="button" aria-pressed={!fromCamera} onClick={() => changeSource("upload")}>
          Upload
        </button>
        <button type="button" aria-pressed={fromCamera} onClick={() => changeSource("camera")}>
          Webcam
        </button>
      </div>}

      {fromCamera ? (
        <div className={`photo-stage camera-stage${camera === "preview" ? " is-live" : ""}`}>
          {camera === "preview" ? (
            <>
              <video ref={video} aria-label="Camera preview" autoPlay playsInline muted
                onCanPlay={() => setCameraReady(true)} />
              <span className="camera-live"><span aria-hidden="true" />{cameraReady ? "Live preview" : "Starting camera…"}</span>
              <div className="camera-frame" aria-hidden="true" />
              {targetLetter && showGuide && (
                <div className="camera-template" aria-hidden="true">
                  <Handshape letter={targetLetter} />
                </div>
              )}
              <p className="camera-prompt">
                {targetLetter && showGuide ? `Match your hand to the ${targetLetter} guide` : "Keep your whole hand inside the frame"}
              </p>
            </>
          ) : preview ? (
            <img src={preview} alt="Photo taken with the webcam" />
          ) : (
            <div className="stage-prompt">
              <span className="lens-icon" aria-hidden="true" />
              <button
                className="button button-secondary"
                type="button"
                onClick={startCamera}
                disabled={camera === "starting"}
              >
                {camera === "starting" ? "Starting camera…" : "Enable camera"}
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
            aria-label="Choose a photo of your hand"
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
                alt="Uploaded photo preview"
                onError={() => {
                  onPhoto(null);
                  setError("Couldn’t read that image. Choose another photo.");
                }}
              />
            ) : (
              <div className="stage-prompt">
                <span className="upload-icon" aria-hidden="true">↑</span>
                <button className="button button-secondary" type="button" onClick={() => fileInput.current.click()}>
                  Choose a photo
                </button>
                <p>or drop a JPEG or PNG here</p>
              </div>
            )}
          </div>
        </>
      )}

      {error && <p className="notice error" role="alert">{error}</p>}
      {fromCamera && camera === "preview" && (
        <div className="camera-controls">
          {targetLetter && (
            <button className="button button-secondary" type="button" aria-pressed={showGuide}
              onClick={() => setShowGuide((visible) => !visible)}>
              Hand guide
            </button>
          )}
          {onLiveFrame ? (
            <button className="button button-secondary camera-shutter" type="button" onClick={stopCamera}>Stop camera</button>
          ) : (
            <button className="button button-primary camera-shutter" type="button" onClick={takePhoto} disabled={!cameraReady}>
              <span aria-hidden="true" /> Take photo
            </button>
          )}
        </div>
      )}
      {photo && (fromCamera ? (
        <button className="button button-secondary photo-action" type="button" onClick={startCamera}>
          Retake photo
        </button>
      ) : (
        <button className="button button-secondary photo-action" type="button" onClick={() => fileInput.current.click()}>
          Change photo
        </button>
      ))}
    </section>
  );
}
