import os
import hashlib
import json
import logging
import re
import threading
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional, List, Tuple

from app.core.config import settings
from app.core.models import ProjectState, CaptionItem, MotionGraphicItem, WordTiming
from app.services.project_manager import project_manager
from app.services.proxy_generator import proxy_generator
from app.services.transcription_service import transcription_service
from app.services.translation_service import translation_service
from app.services.twelve_labs_service import twelve_labs_service
from app.services.media_search_service import media_search_service

try:
    from app.core.logging_setup import get_logger
    logger = get_logger(__name__)
except Exception:  # pragma: no cover
    logger = logging.getLogger(__name__)


def _stage_log(event: str, **fields: Any) -> None:
    try:
        logger.info(event, event=event, **fields)
    except TypeError:
        logger.info("%s %s", event, fields)


def _stage_exception(event: str, **fields: Any) -> None:
    import sys
    exc_info = sys.exc_info()
    try:
        logger.exception(event, event=event, **fields)
    except TypeError:
        # Stdlib logging rejects structured kwargs; keep the *original* exc_info.
        logger.error("%s %s", event, fields, exc_info=exc_info)


def _mark_job_stage(project_id: str, stage: str) -> None:
    """Best-effort auto_job.json stage update so UI/status matches log events."""
    try:
        from app.services import auto_jobs
        auto_jobs._save(project_id, stage=stage)
    except Exception:
        pass


def compute_file_hash(file_path: str) -> str:
    """
    Computes a full-file SHA-256 hash. Fast and collision-free on proxy-sized media.
    """
    if not os.path.exists(file_path):
        return ""
    hasher = hashlib.sha256()
    with open(file_path, "rb") as f:
        while chunk := f.read(1024 * 1024):
            hasher.update(chunk)
    return hasher.hexdigest()


class AutoProductionService:
    def __init__(self):
        self._lock = threading.Lock()

    def get_ingestion_status(self, project_id: str) -> Dict[str, Any]:
        state = project_manager.get_project(project_id)
        if not state:
            return {"status": "none", "is_completed": False}
        ingestion = state.ai_ingestion or {}
        return {
            "status": ingestion.get("status", "none"),
            "video_hash": ingestion.get("video_hash", ""),
            "completed_at": ingestion.get("completed_at"),
            "is_completed": ingestion.get("status") == "completed",
            "summary": ingestion.get("summary", {})
        }

    def run_pipeline(self, project_id, force=False, model_size="base", mode=None, recaption=False, from_stage=None):
        if not self._lock.acquire(blocking=False):
            return {'success':False,'error':'An automatic edit is already running. Wait for it to finish.'}
        try:return self._run_pipeline(project_id,force,model_size,mode=mode,recaption=recaption,from_stage=from_stage)
        finally:self._lock.release()

    def _run_pipeline(
        self,
        project_id: str,
        force: bool = False,
        model_size: str = "base",
        mode=None,
        recaption: bool = False,
        from_stage: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Executes the zero-click auto-production pipeline:
        1. Checks video hash to ensure it runs strictly once per newly uploaded video file.
        2. Whisper dialogue transcription with word timestamps.
        3. Keyword analysis & emphasis for high-contrast badges and subtitle pop.
        4. Neural & dictionary translation (Hindi/Hinglish -> English).
        5. Twelve Labs Multimodal video analysis & credit metering.
        6. Multimodal visual placement:
           - Dimension callouts (e.g., '7 CM', '10 mm') with animated HUD ticks
           - 50/50 vertical split screens with licensed visual proof & citations
           - Cutaway B-roll video inserts with CRT scanlines & badges
           - Reconstructed article / investigative report screens
        7. Saves project state and marks ingestion completed.
        """
        from app.services.pipeline_stages import normalize_from_stage
        start_at = normalize_from_stage(from_stage)
        if recaption:
            force = True
            mode = "captions_only"
            start_at = start_at or "captions"
        elif start_at:
            force = True
        state = project_manager.get_project(project_id)
        if not state:
            return {"success": False, "error": f"Project {project_id} not found"}

        initial_content=state.model_dump(include={"source_media_path","captions","graphics","settings"})
        pdir = settings.projects_dir / project_id
        media_file = None
        if state.source_media_path and os.path.exists(state.source_media_path):
            media_file = state.source_media_path
        elif (pdir / "sub.mov").exists():
            media_file = str(pdir / "sub.mov")
        else:
            for pat in ["*.mp4", "*.mov", "*.m4v", "*.webm"]:
                cand = list(pdir.glob(pat))
                if cand:
                    media_file = str(cand[0])
                    state.source_media_path = media_file
                    break

        if not media_file or not os.path.exists(media_file):
            return {"success": False, "error": "No source video media found in project"}

        video_hash = compute_file_hash(media_file)

        from app.services.finished_reel_understanding import source_role
        if source_role(digest=video_hash)=='finished_reference':
            return {'success':False,'project':state.model_dump(),'error':'113.mov is your finished reference, not raw footage. Upload sub.mov as the source; the finished-reel reference style is already configured. Existing timeline preserved.'}

        from app.services.auto_produce_mode import (
            CAPTIONS_ONLY_MESSAGE,
            cloud_readiness,
            describe_mode,
            resolve_auto_produce_mode,
            visuals_already_produced,
        )
        produce_mode = resolve_auto_produce_mode(mode)
        # Idempotency check: a finished caption pass still allows a later visual run.
        current_ingestion = state.ai_ingestion or {}
        if not start_at and visuals_already_produced(current_ingestion, video_hash, force, produce_mode):
            print(f"[AutoProduction] Video {project_id} with hash {video_hash[:8]} already auto-produced. Skipping duplicate run.")
            return {
                "success": True,
                "already_produced": True,
                "project": state.model_dump(),
                "message": "Project video has already been auto-produced. Skipped to preserve Twelve Labs credits.",
                "ingestion": current_ingestion
            }

        print(f"[AutoProduction] Starting zero-click auto-production pipeline for project '{project_id}' (mode={produce_mode})...")

        from app.services.auto_jobs import mark_stage
        from app.services.editorial_planner import write_json
        from uuid import uuid4
        write_json(pdir/'recovery'/('before-auto-'+uuid4().hex+'.json'),state.model_dump())

        if start_at == "captions":
            state.captions = []
            checkpoint_dir = pdir / "transcription" / "translation_checkpoints"
            if checkpoint_dir.is_dir():
                for stale in checkpoint_dir.glob("*.json"):
                    stale.unlink()
            state.ai_ingestion = {
                **(state.ai_ingestion or {}),
                "caption_layout_pending": True,
                "status": "running",
            }

        # 0. Ensure duration and proxy exist
        if state.duration_seconds <= 1.0:
            dur, wf = proxy_generator.extract_waveform_and_duration(media_file)
            state.duration_seconds = max(1.0, dur)
            if wf:
                state.waveform_data = wf

        mark_stage(project_id, 'transcription', status='running', model_size=model_size)
        if not state.captions:
            state.ai_ingestion = {**(state.ai_ingestion or {}), 'caption_layout_pending': True}
            # Phase 1: Dialogue Transcription (Whisper)
            print(f"[AutoProduction] Phase 1: Transcribing dialogue via Whisper ({model_size})...")
            detected_lang = "en"
            captions: List[CaptionItem] = []
            try:
                detected_lang, captions = transcription_service.transcribe_with_whisper(
                    media_file,
                    words_per_caption=3,
                    task="transcribe",
                    model_size=model_size,
                    domain=getattr(getattr(state, "settings", None), "domain_profile", None),
                )
            except Exception as e:
                from app.services.editorial_planner import safe_error, write_json as _write_json
                detail_msg = safe_error(e)
                error_cause = detail_msg
                error_detail = {
                    'type': type(e).__name__,
                    'message': detail_msg,
                    'stage': 'whisper_transcribe',
                    'model_size': model_size,
                    'media_path': media_file,
                    'errno': getattr(e, 'errno', None),
                }
                # Previously only print()'d — operators saw a generic UI string with no cause.
                logger.error(
                    "Speech transcription failed at stage=whisper_transcribe "
                    "model_size=%s media_path=%s cause=%s",
                    model_size,
                    media_file,
                    detail_msg,
                    exc_info=True,
                )
                try:
                    _write_json(pdir / 'transcription' / 'last_failure.json', {
                        'video_hash': video_hash,
                        'error_cause': error_cause,
                        'error_detail': error_detail,
                        'stage': 'whisper_transcribe',
                        'failed_at': datetime.now().isoformat(),
                    })
                except Exception as write_exc:
                    logger.error(
                        "Could not persist transcription/last_failure.json: %s",
                        safe_error(write_exc),
                        exc_info=True,
                    )
                if not captions:
                    # Keep the stable operator prefix; also return cause fields so
                    # UI / auto_job.json / status API are actionable.
                    mark_stage(project_id, 'transcription', status='failed')
                    return {
                        'success': False,
                        'error': (
                            'Speech transcription failed. Existing project was preserved; '
                            'no placeholder dialogue was generated. Underlying error: '
                            + detail_msg
                        ),
                        'error_cause': error_cause,
                        'error_detail': error_detail,
                        'stage': 'whisper_transcribe',
                    }

            # Keep original speech for audit — including empty ASR — so operators can
            # tell "Whisper returned []" apart from "exception before any write".
            write_json(pdir/'transcription'/'native_source.json', {
                'video_hash': video_hash, 'language': detected_lang,
                'captions': [c.model_dump() for c in captions],
                'timing_basis': 'ASR word estimates; not independently certified',
                'caption_count': len(captions),
            })
            # Empty segment iteration after VAD/info must not silently become captions=[]
            # and look like a successful captions_only run. Fail closed with a cause.
            if not captions:
                cause = (
                    'empty_asr_segments: Whisper completed but produced no caption '
                    'segments (VAD kept audio and/or language was detected, yet the '
                    'segment iterator yielded nothing usable after filters).'
                )
                error_detail = {
                    'type': 'EmptyASRSegments',
                    'message': cause,
                    'stage': 'whisper_empty_segments',
                    'model_size': model_size,
                    'media_path': media_file,
                    'detected_language': detected_lang,
                    'caption_count': 0,
                }
                logger.error(
                    "Speech transcription produced zero segments at stage=whisper_empty_segments "
                    "model_size=%s media_path=%s language=%s",
                    model_size,
                    media_file,
                    detected_lang,
                )
                try:
                    write_json(pdir / 'transcription' / 'last_failure.json', {
                        'video_hash': video_hash,
                        'error_cause': cause,
                        'error_detail': error_detail,
                        'stage': 'whisper_empty_segments',
                        'failed_at': datetime.now().isoformat(),
                    })
                except Exception as write_exc:
                    from app.services.editorial_planner import safe_error
                    logger.error(
                        "Could not persist transcription/last_failure.json: %s",
                        safe_error(write_exc),
                        exc_info=True,
                    )
                return {
                    'success': False,
                    'error': (
                        'Speech transcription failed. Existing project was preserved; '
                        'no placeholder dialogue was generated. Underlying error: '
                        + cause
                    ),
                    'error_cause': cause,
                    'error_detail': error_detail,
                    'stage': 'whisper_empty_segments',
                }
            if detected_lang == 'en':
                for caption in captions:
                    caption.translated_text = caption.text
            state.detected_language = detected_lang
            state.captions = captions
            state.duration_seconds = max(state.duration_seconds, captions[-1].end + 0.5)

        # Never ask translation to invent words from structurally corrupt ASR.
        from app.services.transcript_quality import transcript_issues
        speech_issues = transcript_issues(state.captions)
        if speech_issues:
            write_json(pdir/'transcription'/'rejected_source.json', {
                'video_hash': video_hash, 'issues': speech_issues,
                'captions': [c.model_dump() for c in state.captions]})
            try:
                repaired_lang, repaired = transcription_service.transcribe_with_whisper(
                    media_file, words_per_caption=3, task='transcribe', model_size='medium',
                    domain=getattr(getattr(state, "settings", None), "domain_profile", None))
                remaining = transcript_issues(repaired)
                if not repaired or remaining:
                    raise ValueError('; '.join(remaining[:5]) or 'No speech recognized')
                state.ai_ingestion = {**(state.ai_ingestion or {}), 'caption_layout_pending': True}
                state.detected_language = repaired_lang
                state.captions = repaired
                write_json(pdir/'transcription'/'native_source.json', {
                    'video_hash': video_hash, 'language': repaired_lang,
                    'captions': [c.model_dump() for c in repaired],
                    'recovery_model': 'medium', 'timing_basis': 'ASR estimates; not independently certified'})
            except Exception as exc:
                from app.services.editorial_planner import safe_error
                detail_msg = safe_error(exc)
                logger.error(
                    "Speech quality-gate retry failed at stage=whisper_medium_retry cause=%s",
                    detail_msg,
                    exc_info=True,
                )
                mark_stage(project_id, 'transcription', status='failed')
                return {
                    'success': False,
                    'project': state.model_dump(),
                    'error': (
                        'Speech recognition produced unreadable text or invalid timings. '
                        'Stronger local retry failed: ' + detail_msg
                    ),
                    'error_cause': detail_msg,
                    'error_detail': {
                        'type': type(exc).__name__,
                        'message': detail_msg,
                        'stage': 'whisper_medium_retry',
                        'issues': speech_issues[:20],
                    },
                    'stage': 'whisper_medium_retry',
                }

        # Ensure subtitle translation runs for non-English or Devanagari speech
        translation_errors = []
        if start_at == "translation":
            for caption in state.captions:
                caption.translated_text = ""
            checkpoint_dir = pdir / "transcription" / "translation_checkpoints"
            if checkpoint_dir.is_dir():
                for stale in checkpoint_dir.glob("*.json"):
                    stale.unlink()
        mark_stage(project_id, 'transcription', status='complete')
        needs_translation = (
            state.detected_language != 'en'
            or any(translation_service.is_devanagari(c.text) for c in state.captions)
            or any(translation_service.is_devanagari(c.translated_text or '') for c in state.captions)
            or any(not (c.translated_text or '').strip() for c in state.captions)
        )
        def _english_ready(caption) -> bool:
            english = caption.translated_text or ""
            return bool(english.strip()) and not translation_service.is_devanagari(english) and not translation_service.is_transliteration_fragment(caption.text, english)

        is_already_translated = (
            state.detected_language != 'en'
            and all(_english_ready(c) for c in state.captions)
            and any((c.translated_text or '') != c.text for c in state.captions)
        )
        if any(translation_service.is_devanagari(c.text) and not _english_ready(c) for c in state.captions):
            needs_translation = True
        translation_preference = translation_service.translation_backend_preference()
        gemini_key_present = False
        try:
            from app.core.config import get_provider_key
            gemini_key_present = bool(get_provider_key("GEMINI_API_KEY"))
        except Exception:
            gemini_key_present = bool(os.getenv("GEMINI_API_KEY"))
        _stage_log(
            "translation_stage_decision",
            project_id=project_id,
            stage="translation",
            needs_translation=needs_translation,
            is_already_translated=is_already_translated,
            detected_language=state.detected_language,
            caption_count=len(state.captions or []),
            preference=translation_preference,
            gemini_key_present=gemini_key_present,
            translation_backend_env=os.getenv("TRANSLATION_BACKEND"),
            local_translation_model=os.getenv("LOCAL_TRANSLATION_MODEL") or "facebook/nllb-200-distilled-600M",
        )
        mark_stage(
            project_id,
            'translation',
            status='running' if (needs_translation and not is_already_translated) else 'skipped',
        )
        if needs_translation and not is_already_translated:
            _mark_job_stage(project_id, "translation")
            _stage_log(
                "translation_start",
                project_id=project_id,
                stage="translation",
                detected_language=state.detected_language,
                caption_count=len(state.captions or []),
                preference=translation_preference,
                gemini_key_present=gemini_key_present,
            )
            try:
                from app.services.caption_mappings import list_mappings
                state.captions = translation_service.join_hindi_clauses(state.captions)
                state.captions = translation_service.restore_sentences(
                    state.captions,
                    domain=getattr(getattr(state, "settings", None), "domain_profile", None),
                )
                state.captions = translation_service.apply_saved_edits(state.captions, list_mappings(project_id))
                state.captions = translation_service.translate_captions_list(
                    state.captions,
                    checkpoint_dir=pdir / 'transcription' / 'translation_checkpoints',
                    domain=getattr(getattr(state, "settings", None), "domain_profile", None),
                )
                mark_stage(project_id, 'translation', status='complete')
                _stage_log(
                    "translation_end",
                    project_id=project_id,
                    stage="translation",
                    caption_count=len(state.captions or []),
                    preference=translation_preference,
                )
            except Exception as exc:
                from app.services.editorial_planner import safe_error
                mark_stage(project_id, 'translation', status='failed')
                _stage_exception(
                    "translation_failed",
                    project_id=project_id,
                    stage="translation",
                    preference=translation_preference,
                    gemini_key_present=gemini_key_present,
                    error=str(exc)[:500],
                )
                translation_errors.append('Subtitle translation failed: ' + safe_error(exc))
        else:
            _stage_log(
                "translation_skipped",
                project_id=project_id,
                stage="translation",
                reason="already_translated" if is_already_translated else "not_needed",
                detected_language=state.detected_language,
                caption_count=len(state.captions or []),
                preference=translation_preference,
            )

        if not translation_errors and (state.ai_ingestion or {}).get('caption_layout_pending'):
            from app.services.caption_mappings import list_mappings
            state.captions = translation_service.restore_sentences(
                state.captions,
                domain=getattr(getattr(state, "settings", None), "domain_profile", None),
            )
            state.captions = translation_service.apply_saved_edits(state.captions, list_mappings(project_id))
            state.ai_ingestion['caption_layout_pending'] = False
            state.ai_ingestion['caption_layout_note'] = 'Captions stay as spoken sentences. Edited lines are kept.'

        latest=project_manager.get_project(project_id)
        if not latest or latest.model_dump(include={"source_media_path","captions","graphics","settings"}) != initial_content:
            report = {'status': 'conflict', 'run_id': 'subtitle-conflict', 'stage': 'subtitles',
                      'errors': ['Project changed while subtitles were processing. Existing edits were preserved.']}
            write_json(pdir/'editorial'/'latest.json', report)
            return {'success': False, 'project': latest.model_dump() if latest else state.model_dump(),
                    'editorial_report': report, 'error': report['errors'][0]}
        if latest:
            project_manager.save_project(state)
            initial_content=project_manager.get_project(project_id).model_dump(include={"source_media_path","captions","graphics","settings"})
            write_json(pdir/"editorial"/"checkpoint.json",initial_content)

        if translation_errors:
            _mark_job_stage(project_id, "translation")
            _stage_log(
                "translation_blocked",
                project_id=project_id,
                stage="translation",
                error_count=len(translation_errors),
            )
            report = {'status': 'blocked', 'run_id': 'translation-needs-review',
                      'errors': translation_errors, 'stage': 'translation', 'decisions': [],
                      'auto_produce_mode': produce_mode}
            write_json(pdir/'editorial'/'latest.json', report)
            return {'success': False, 'project': state.model_dump(), 'editorial_report': report,
                    'error': 'Translation needs attention before graphics can be planned.'}

        mode_meta = describe_mode(produce_mode)
        caption_note = (state.ai_ingestion or {}).get('caption_layout_note')

        def _finish_captions_only(*, reason: str, blockers: Optional[List[str]] = None):
            """Mark ingestion complete after local captions; skip cloud editorial."""
            from uuid import uuid4 as _uuid4
            run_id = 'captions-only-' + _uuid4().hex[:10]
            summary = {
                'captions_count': len(state.captions),
                'graphics_count': len(state.graphics),
                'inserted': 0,
                'needs_review': 0,
                'outcome': 'captions_only',
                'auto_produce_mode': 'captions_only' if produce_mode == 'captions_only' else produce_mode,
                'captions_only_reason': reason,
                'cloud_blockers': blockers or [],
                **mode_meta,
            }
            report = {
                'status': 'complete',
                'run_id': run_id,
                'stage': 'captions_only_complete',
                'errors': [CAPTIONS_ONLY_MESSAGE] + (blockers or []),
                'decisions': [],
                'inserted': 0,
                'outcome': 'captions_only',
                'auto_produce_mode': produce_mode,
                'message': CAPTIONS_ONLY_MESSAGE,
            }
            from app.services.shortform_pipeline import run_shortform_agents
            _, shortform = run_shortform_agents(state, list(state.graphics), [], False, pdir / 'editorial' / run_id)
            summary['shortform'] = {'style_pack': shortform['style_pack'], 'hook': (shortform['story'].get('spine') or {}).get('hook', ''), 'viral_score': shortform['story'].get('viral_score', 0)}
            report['shortform'] = summary['shortform']
            write_json(pdir / 'editorial' / 'latest.json', report)
            write_json(pdir / 'thumbnails' / 'visual_reasoning_log.json', [])
            previous_ingestion = state.ai_ingestion or {}
            shortform_block = previous_ingestion.get('shortform')
            from app.services.shortform_pipeline import carry_storyline
            state.ai_ingestion = carry_storyline({
                'caption_layout_note': caption_note,
                'status': 'completed',
                'video_hash': video_hash,
                'completed_at': datetime.now().isoformat(),
                'summary': summary,
                'editorial_run': run_id,
                'errors': report['errors'],
                'auto_produce_mode': produce_mode,
                'shortform': shortform_block,
            }, previous_ingestion)
            project_manager.save_project(state)
            return {
                'success': True,
                'project': state.model_dump(),
                'ingestion': state.ai_ingestion,
                'summary': summary,
                'reasoning_log': [],
                'editorial_report': report,
                'message': CAPTIONS_ONLY_MESSAGE,
            }

        if produce_mode == 'captions_only':
            return _finish_captions_only(reason='mode_captions_only')

        ready, blockers = cloud_readiness()
        if not ready:
            # Full requested but cloud not opted in / keys missing → captions stay usable.
            return _finish_captions_only(reason='full_cloud_unavailable', blockers=blockers)

        # Separate video understanding, editorial planning and asset review.
        from app.services.editorial_planner import run_editorial, write_json
        mark_stage(project_id, 'editorial', status='running')
        _mark_job_stage(project_id, "editorial")
        _stage_log(
            "editorial_stage_start",
            project_id=project_id,
            stage="editorial",
            after="translation",
        )
        protected=[g for g in state.graphics if not g.parameters.get('editorial_generated')]
        editorial_start = start_at if start_at in ("understanding", "plan", "pictures", "timeline") else "understanding"
        generated,reasoning_log,report=run_editorial(state,media_file,protected,start_at=editorial_start)
        mark_stage(
            project_id,
            'editorial',
            status='complete' if report.get('status') == 'complete' else report.get('status', 'finished'),
        )
        report['auto_produce_mode'] = produce_mode
        if translation_errors:
            report['errors'] = report.get('errors', []) + translation_errors
            report['status'] = 'blocked'
            write_json(pdir/'editorial'/'latest.json', report)
        latest=project_manager.get_project(project_id)
        has_manual_conflicts = False
        if latest:
            manual_latest = [g.model_dump() for g in latest.graphics if not g.parameters.get('editorial_generated')]
            manual_init = [g for g in initial_content.get('graphics', []) if not g.get('parameters', {}).get('editorial_generated')]
            if manual_latest != manual_init:
                has_manual_conflicts = True
        if not latest or latest.model_dump(include={"source_media_path","captions","graphics","settings"})!=initial_content:
            report.update(status='conflict',errors=report.get('errors',[])+['Timeline content changed during processing. Saved results require review.'])
            write_json(pdir/'editorial'/'latest.json',report)
            return {'success':True,'project':latest.model_dump() if latest else state.model_dump(),'editorial_report':report,'reasoning_log':reasoning_log}
        if report['status']=='complete':
            current_protected = [g for g in (latest.graphics if latest else state.graphics) if not g.parameters.get('editorial_generated')]
            state.graphics=sorted(current_protected+generated,key=lambda g:g.start)
            project_manager.save_project(state)
        # On a cloud failure retain all existing graphics; successfully generated captions remain usable.
        write_json(pdir/'thumbnails'/'visual_reasoning_log.json',reasoning_log)
        summary={'captions_count':len(state.captions),'graphics_count':len(state.graphics),'inserted':len(state.graphics),'needs_review':report.get('needs_review',0),'outcome':report.get('outcome'),'scorecard':report.get('scorecard'),'auto_produce_mode':produce_mode,**mode_meta}
        from app.services.shortform_pipeline import carry_storyline
        previous_ingestion = state.ai_ingestion or {}
        state.ai_ingestion = carry_storyline({'caption_layout_note':caption_note,'status':{'needs_attention':'needs_review','complete_with_gaps':'completed_with_gaps'}.get(report.get('outcome'),'needs_review' if report.get('needs_review') and not report.get('inserted') else 'completed') if report['status']=='complete' else 'needs_configuration','video_hash':video_hash,'completed_at':datetime.now().isoformat(),'summary':summary,'editorial_run':report['run_id'],'errors':report['errors'],'auto_produce_mode':produce_mode}, previous_ingestion)
        from app.services.overlay_styles import selection_from_state
        choice_made, _chosen, _note = selection_from_state(state)
        from app.services.compare_tracks import build_compare, scenes_ready, selected_look
        compare_look = str(((state.ai_ingestion or {}).get("compare") or {}).get("look") or "").strip()
        chosen_look = selected_look(state)
        if choice_made and state.captions and (not scenes_ready(state) or (chosen_look and compare_look != chosen_look)):
            try:
                build_compare(state)
            except Exception:
                pass
        project_manager.save_project(state)
        return {'success':True,'project':state.model_dump(),'ingestion':state.ai_ingestion,'summary':summary,'reasoning_log':reasoning_log,'editorial_report':report}

auto_production_service = AutoProductionService()
