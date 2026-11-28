"""Render revision ratings and progress summaries."""
from html import escape

LEVELS = ('Not started', 'Low confidence', 'High confidence', 'Expert')


class RevisionProgress:
    def __init__(self, root, link):
        self.root = root
        self.link = link
        self.entries = {}

    def control(self, key, title):
        levels = escape('|'.join(LEVELS))
        markers = ''.join(
            f'<button type="button" data-level="{i}" aria-pressed="{str(i == 0).lower()}" disabled>{level}</button>'
            for i, level in enumerate(LEVELS)
        )
        title = escape(title)
        return (f'<div class="revision-rating" role="group" aria-label="Revision confidence for {title}" data-level="0">'
                '<span class="revision-rating-heading">Revision confidence</span>'
                f'<input type="range" min="0" max="{len(LEVELS)-1}" step="1" value="0" '
                f'data-revision-key="{escape(key)}" data-level-labels="{levels}" '
                f'aria-label="Revision confidence for {title}" aria-valuetext="{LEVELS[0]}" disabled>'
                f'<div class="revision-rating-markers">{markers}</div></div>')

    def register(self, subject, topicpage, page, key, title, *, anchor=''):
        entries = self.entries.setdefault(topicpage, [])
        if key in entries:
            raise ValueError(f'Duplicate revision key: {key}')
        entries.append(key)
        subject_url = self.link(page, self.root / subject / 'index.html')
        anchor_attr = f' id="{escape(anchor)}"' if anchor else ''
        return (f'<div class="revision-rating-panel"{anchor_attr}>'
                f'{self.control(key, title)}'
                f'<a href="{subject_url}">Subject progress</a></div>')

    def summary(self, keys):
        scope = escape(' '.join(keys))
        return (f'<div class="revision-summary" data-revision-scope="{scope}" aria-live="polite">'
                '<span class="revision-completion"><strong data-revision-coverage>0%</strong> complete</span>'
                '<span class="revision-confidence" data-revision-confidence data-level="0">Confidence 0.00/10</span>'
                '</div>')

    def topic_progress(self, page, title):
        return (f'<section class="revision-topic-summary" aria-label="Revision progress for {escape(title)}">'
                f'{self.summary(self.entries[page])}</section>')
