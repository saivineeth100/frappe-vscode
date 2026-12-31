import assert from 'node:assert/strict';
import * as fs from 'node:fs';
import * as os from 'node:os';
import * as path from 'node:path';
import test from 'node:test';
import {
    buildBackupArgv,
    buildRestoreArgv,
    checkBackupDiskSpace,
    listSiteBackupArtifacts,
    validateClonePlan,
    verifyBackupArtifact,
    verifyBackupArtifactAsync,
} from '../../src/commands/backup_commands.ts';

test('backup_commands builds safe argv, lists/verifies artifacts with SHA-256, and rejects traversal/self-clone (F075)', () => {
    const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'frappe-backup-'));
    try {
        const backupsDir = path.join(tmp, 'sites', 'site1.local', 'private', 'backups');
        fs.mkdirSync(backupsDir, { recursive: true });
        const dbFile = path.join(backupsDir, '20261224_120000-site1_local-database.sql.gz');
        const cfgFile = path.join(backupsDir, '20261224_120000-site1_local-site_config_backup.json');
        fs.writeFileSync(dbFile, 'fake-gzip-db-bytes');
        fs.writeFileSync(cfgFile, '{"db_name":"site1"}');

        assert.deepEqual(buildBackupArgv({ site: 'site1.local', withFiles: false }), [
            '--site',
            'site1.local',
            'backup',
        ]);
        assert.deepEqual(buildBackupArgv({ site: 'site1.local', withFiles: true }), [
            '--site',
            'site1.local',
            'backup',
            '--with-files',
        ]);

        const artifacts = listSiteBackupArtifacts(tmp, 'site1.local');
        assert.equal(artifacts.length, 1);
        assert.equal(artifacts[0].hasFiles, false);

        const verified = verifyBackupArtifact(tmp, 'site1.local', dbFile);
        assert.equal(verified.ok, true);
        assert.equal(verified.sha256?.length, 64);

        const escaped = verifyBackupArtifact(tmp, 'site1.local', path.join(tmp, 'sites', 'common_site_config.json'));
        assert.equal(escaped.ok, false);

        assert.deepEqual(buildRestoreArgv({ targetSite: 'staging.local', dbBackupPath: dbFile }), [
            '--site',
            'staging.local',
            'restore',
            dbFile,
        ]);

        const selfClone = validateClonePlan({
            sourceSite: 'site1.local',
            targetSite: 'site1.local',
            dbBackupPath: dbFile,
        });
        assert.equal(selfClone.ok, false);

        const validClone = validateClonePlan({
            sourceSite: 'site1.local',
            targetSite: 'clone.local',
            dbBackupPath: dbFile,
        });
        assert.equal(validClone.ok, true);
    } finally {
        fs.rmSync(tmp, { recursive: true, force: true });
    }
});

test('backup listing separates public vs private tarballs, streams SHA-256, and checks disk space', async () => {
    const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'frappe-bk-tar-'));
    try {
        const bkDir = path.join(tmp, 'sites', 'site1.local', 'private', 'backups');
        fs.mkdirSync(bkDir, { recursive: true });
        const dbFile = path.join(bkDir, '20261225_120000-site1_local-database.sql.gz');
        const privFile = path.join(bkDir, '20261225_120000-site1_local-private-files.tar');
        fs.writeFileSync(dbFile, 'SELECT 1;\n'.repeat(500));
        fs.writeFileSync(privFile, 'private-archive');

        const listed = listSiteBackupArtifacts(tmp, 'site1.local');
        assert.equal(listed.length, 1);
        assert.equal(listed[0].publicFilesPath, undefined, 'private-files.tar must not be matched as publicFilesPath');
        assert.equal(listed[0].privateFilesPath, fs.realpathSync(privFile));
        assert.equal(listed[0].hasFiles, true);

        const pubFile = path.join(bkDir, '20261225_120000-site1_local-files.tar');
        fs.writeFileSync(pubFile, 'public-archive');
        const listed2 = listSiteBackupArtifacts(tmp, 'site1.local');
        assert.equal(listed2[0].publicFilesPath, fs.realpathSync(pubFile));
        assert.equal(listed2[0].privateFilesPath, fs.realpathSync(privFile));

        const syncVer = verifyBackupArtifact(tmp, 'site1.local', dbFile);
        const asyncVer = await verifyBackupArtifactAsync(tmp, 'site1.local', dbFile);
        assert.equal(syncVer.ok, true);
        assert.equal(asyncVer.ok, true);
        assert.equal(asyncVer.sha256, syncVer.sha256);

        const okDisk = checkBackupDiskSpace(tmp, 'site1.local', 1024);
        assert.equal(okDisk.ok, true);
        const hugeDisk = checkBackupDiskSpace(tmp, 'site1.local', Number.MAX_SAFE_INTEGER);
        assert.equal(hugeDisk.ok, false);
    } finally {
        fs.rmSync(tmp, { recursive: true, force: true });
    }
});

test('backup path helpers reject traversal site names', () => {
    const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'frappe-bk-trav-'));
    try {
        const bench = path.join(tmp, 'bench');
        fs.mkdirSync(path.join(bench, 'sites'), { recursive: true });
        fs.writeFileSync(path.join(tmp, 'apps.txt'), 'secret_app\n', 'utf8');

        assert.deepEqual(listSiteBackupArtifacts(bench, '../..'), []);
        assert.equal(checkBackupDiskSpace(bench, '../..').ok, false);
        assert.equal(verifyBackupArtifact(bench, '../..', path.join(tmp, 'apps.txt')).ok, false);
    } finally {
        fs.rmSync(tmp, { recursive: true, force: true });
    }
});
