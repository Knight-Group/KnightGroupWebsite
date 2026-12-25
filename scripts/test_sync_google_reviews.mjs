import { describe, it, afterEach } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
const sync = require('./sync-google-reviews.js');

const originalFetch = globalThis.fetch;
const ENV_KEYS = [
    'GBP_ACCOUNT_NAME',
    'GBP_ACCOUNT_ID',
    'GBP_ACCOUNT_HINT',
    'KNIGHTGROUP_GBP_ACCOUNT_NAME',
    'KNIGHTGROUP_GBP_LOCATION_NAME',
    'KG_GBP_LOCATION_ID',
    'GBP_LOCATION_NAME',
    'GBP_LOCATION_TITLE',
    'GBP_ALLOW_COUNT_DROP',
];
const savedEnv = Object.fromEntries(ENV_KEYS.map((k) => [k, process.env[k]]));

afterEach(() => {
    globalThis.fetch = originalFetch;
    for (const key of ENV_KEYS) {
        if (savedEnv[key] === undefined) delete process.env[key];
        else process.env[key] = savedEnv[key];
    }
});

function withTempDir(fn) {
    const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'kg-reviews-test-'));
    try {
        return fn(dir);
    } finally {
        fs.rmSync(dir, { recursive: true, force: true });
    }
}

function samplePayload(overrides = {}) {
    return {
        ratingValue: 5.0,
        reviewCount: 42,
        fetchedAt: '2026-12-24T00:00:00.000Z',
        source: {
            account: 'accounts/123',
            location: 'locations/999',
            locationTitle: 'Knight Group',
        },
        reviews: [
            {
                name: 'Alex Homeowner',
                meta: 'Google review',
                date: '2026-12-20',
                text: 'Great drywall repair in Clearwater.',
                stars: 5,
                avatarColor: '#1d4ed8',
                replied: false,
            },
        ],
        ...overrides,
    };
}

describe('sync-google-reviews fail-closed brand & account selection', () => {
    it('fails closed when explicit GBP_ACCOUNT_NAME is missing instead of falling back', () => {
        process.env.GBP_ACCOUNT_NAME = 'accounts/999999';
        assert.throws(
            () => sync.selectAccount([{ name: 'accounts/111111', accountName: 'Knight Group' }]),
            /Configured GBP account accounts\/999999 not found/
        );
    });

    it('selects explicit GBP_ACCOUNT_NAME when present', () => {
        process.env.GBP_ACCOUNT_NAME = 'accounts/222';
        const chosen = sync.selectAccount([
            { name: 'accounts/111', accountName: 'Other' },
            { name: 'accounts/222', accountName: 'Knight Group' },
        ]);
        assert.equal(chosen.name, 'accounts/222');
    });

    it('fails closed when explicit KNIGHTGROUP_GBP_LOCATION_NAME is missing instead of fuzzy matching', () => {
        process.env.KNIGHTGROUP_GBP_LOCATION_NAME = 'locations/555555';
        assert.throws(
            () => sync.selectLocation([{ name: 'locations/777777', title: 'Knight Group' }]),
            /Configured Knight Group GBP location locations\/555555 not found/
        );
    });

    it('enforces strict single-brand allowlist + blocklist in assertKnightGroupLocation', () => {
        delete process.env.KNIGHTGROUP_GBP_LOCATION_NAME;
        delete process.env.KG_GBP_LOCATION_ID;

        assert.throws(
            () => sync.assertKnightGroupLocation({ name: 'locations/1248159491432428151', title: 'Knight Group' }),
            /Refusing to sync/
        );
        assert.throws(
            () => sync.assertKnightGroupLocation({ name: 'locations/100', title: 'Screen Team' }),
            /Refusing to sync/
        );
        assert.throws(
            () => sync.assertKnightGroupLocation({ name: 'locations/200', title: 'Acme Unrelated Plumbing' }),
            /Refusing to sync unverified location/
        );
        assert.doesNotThrow(() =>
            sync.assertKnightGroupLocation({ name: 'locations/300', title: 'Knight Group Handyman Services' })
        );

        process.env.KNIGHTGROUP_GBP_LOCATION_NAME = 'locations/400';
        assert.doesNotThrow(() =>
            sync.assertKnightGroupLocation({ name: 'locations/400', title: 'KG Field Office' })
        );
    });
});

describe('sync-google-reviews payload integrity & atomic writes', () => {
    it('fails closed on zero reviews, invalid rating, or suspicious >50% reviewCount drop', () => {
        assert.throws(
            () => sync.assertValidReviewPayload(samplePayload({ reviewCount: 0 }), { existingFeedPath: null }),
            /invalid reviewCount/
        );
        assert.throws(
            () => sync.assertValidReviewPayload(samplePayload({ ratingValue: 0 }), { existingFeedPath: null }),
            /invalid ratingValue/
        );
        assert.throws(
            () => sync.assertValidReviewPayload(samplePayload({ reviews: [] }), { existingFeedPath: null }),
            /zero reviews/
        );

        withTempDir((dir) => {
            const feedPath = path.join(dir, 'google-reviews.json');
            fs.writeFileSync(feedPath, JSON.stringify(samplePayload({ reviewCount: 50 })), 'utf8');

            assert.throws(
                () => sync.assertValidReviewPayload(samplePayload({ reviewCount: 10 }), { existingFeedPath: feedPath }),
                /suspicious reviewCount drop/
            );
            assert.doesNotThrow(() =>
                sync.assertValidReviewPayload(samplePayload({ reviewCount: 10 }), {
                    existingFeedPath: feedPath,
                    allowCountDrop: true,
                })
            );
            assert.doesNotThrow(() =>
                sync.assertValidReviewPayload(samplePayload({ reviewCount: 51 }), { existingFeedPath: feedPath })
            );

            fs.writeFileSync(feedPath, '{corrupt json', 'utf8');
            assert.throws(
                () => sync.assertValidReviewPayload(samplePayload({ reviewCount: 51 }), { existingFeedPath: feedPath }),
                /unreadable\/corrupt JSON/
            );
        });
    });

    it('writes JSON atomically without temp file residue', () => {
        withTempDir((dir) => {
            const feedPath = path.join(dir, 'google-reviews.json');
            const entityPath = path.join(dir, 'entity.json');
            const homePath = path.join(dir, 'home-reviews.json');

            fs.writeFileSync(entityPath, JSON.stringify({ '@type': 'LocalBusiness' }), 'utf8');

            const payload = samplePayload({ reviewCount: 44, ratingValue: 4.9 });
            sync.writeOutput(payload, false, feedPath);
            sync.writeEntityRating(payload, false, entityPath);
            sync.writeHomeReviews(payload, false, homePath);

            assert.equal(JSON.parse(fs.readFileSync(feedPath, 'utf8')).reviewCount, 44);
            assert.equal(JSON.parse(fs.readFileSync(entityPath, 'utf8')).aggregateRating.reviewCount, '44');
            assert.equal(JSON.parse(fs.readFileSync(homePath, 'utf8')).length, 1);

            const files = fs.readdirSync(dir).sort();
            assert.deepEqual(files, ['entity.json', 'google-reviews.json', 'home-reviews.json']);
        });
    });
});

describe('sync-google-reviews bounded pagination & HTTP timeout hygiene', () => {
    it('passes an AbortSignal timeout to fetch and aggregates valid pages', async () => {
        const signals = [];
        let calls = 0;
        globalThis.fetch = async (_url, init) => {
            calls += 1;
            signals.push(init && init.signal);
            if (calls === 1) {
                return new Response(
                    JSON.stringify({
                        reviews: [{ starRating: 'FIVE', comment: 'Page 1', reviewer: { displayName: 'A' } }],
                        totalReviewCount: 2,
                        averageRating: 5.0,
                        nextPageToken: 'tok-2',
                    }),
                    { status: 200, headers: { 'Content-Type': 'application/json' } }
                );
            }
            return new Response(
                JSON.stringify({
                    reviews: [{ starRating: 'FIVE', comment: 'Page 2', reviewer: { displayName: 'B' } }],
                    totalReviewCount: 2,
                    averageRating: 5.0,
                }),
                { status: 200, headers: { 'Content-Type': 'application/json' } }
            );
        };

        const result = await sync.listAllReviews('tok', 'accounts/1', 'locations/2');
        assert.equal(result.reviews.length, 2);
        assert.equal(signals.length, 2);
        assert.ok(signals.every((s) => s instanceof AbortSignal));
    });

    it('fails closed on repeated nextPageToken cycle in reviews and locations', async () => {
        globalThis.fetch = async () =>
            new Response(
                JSON.stringify({
                    reviews: [{ starRating: 'FIVE', comment: 'Loop' }],
                    nextPageToken: 'stuck-token',
                }),
                { status: 200, headers: { 'Content-Type': 'application/json' } }
            );

        await assert.rejects(
            () => sync.listAllReviews('tok', 'accounts/1', 'locations/2'),
            /repeated pageToken/
        );

        globalThis.fetch = async () =>
            new Response(
                JSON.stringify({
                    locations: [{ name: 'locations/1', title: 'Knight Group' }],
                    nextPageToken: 'stuck-loc-token',
                }),
                { status: 200, headers: { 'Content-Type': 'application/json' } }
            );

        await assert.rejects(
            () => sync.listAllLocations('tok', 'accounts/1'),
            /repeated pageToken/
        );
    });

    it('fails closed when pagination exceeds MAX_PAGES', async () => {
        let idx = 0;
        globalThis.fetch = async () => {
            idx += 1;
            return new Response(
                JSON.stringify({
                    reviews: [],
                    nextPageToken: `page-${idx}`,
                }),
                { status: 200, headers: { 'Content-Type': 'application/json' } }
            );
        };

        await assert.rejects(
            () => sync.listAllReviews('tok', 'accounts/1', 'locations/2'),
            /exceeded MAX_PAGES/
        );
        assert.equal(idx, sync.MAX_PAGES);
    });
});
