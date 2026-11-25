import jenkins.model.Jenkins
import hudson.security.HudsonPrivateSecurityRealm
import hudson.security.FullControlOnceLoggedInAuthorizationStrategy
import org.jenkinsci.plugins.workflow.job.WorkflowJob
import org.jenkinsci.plugins.workflow.cps.CpsFlowDefinition

def j = Jenkins.get()
if (!(j.getSecurityRealm() instanceof HudsonPrivateSecurityRealm)) {
    def realm = new HudsonPrivateSecurityRealm(false)
    realm.createAccount('admin_ci', new File('/run/secrets/jenkins_admin_password').text.trim())
    j.setSecurityRealm(realm)
    def strategy = new FullControlOnceLoggedInAuthorizationStrategy()
    strategy.setAllowAnonymousRead(false)
    j.setAuthorizationStrategy(strategy)
}
def source = new File('/opt/novaservicios-source/Jenkinsfile')
if (source.exists() && j.getItem('NovaServicios') == null) {
    def job = j.createProject(WorkflowJob.class, 'NovaServicios')
    job.setDefinition(new CpsFlowDefinition(source.text, true))
    job.setDescription('Validación del proyecto académico local. Fuente limpia exportada desde Git.')
    job.save()
}
j.save()
